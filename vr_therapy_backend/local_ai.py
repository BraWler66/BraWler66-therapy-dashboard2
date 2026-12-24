"""
AI that runs on this computer, so a session needs no paid API key:
the fine-tuned Mistral (llama.cpp), speech recognition (faster-whisper) and
the spoken voice (Kokoro). Model files live in settings.LOCAL_MODELS_DIR.
"""

import asyncio
import io
import os
import logging
import re
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Optional

import requests

from config import settings

logger = logging.getLogger(__name__)


def _models(*parts: str) -> Path:
    return Path(settings.LOCAL_MODELS_DIR, *parts)


_job = None  # held open for as long as this process lives


def _tie_to_this_process(child: subprocess.Popen) -> None:
    """Make Windows end the child when this process ends, even if it is killed.

    Without this a leftover model server keeps the graphics card's memory.
    """
    global _job
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes

    class Limits(ctypes.Structure):  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
        _fields_ = [
            ("process_time", ctypes.c_int64), ("job_time", ctypes.c_int64),
            ("flags", wintypes.DWORD), ("min_set", ctypes.c_size_t),
            ("max_set", ctypes.c_size_t), ("active", wintypes.DWORD),
            ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD),
            ("scheduling", wintypes.DWORD), ("io", ctypes.c_uint64 * 6),
            ("memory", ctypes.c_size_t * 4),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel.SetInformationJobObject.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    if _job is None:
        job = kernel.CreateJobObjectW(None, None)
        limits = Limits(flags=0x2000)  # KILL_ON_JOB_CLOSE
        if not job or not kernel.SetInformationJobObject(
            job, 9, ctypes.byref(limits), ctypes.sizeof(limits)
        ):
            logger.warning(f"Mistral may outlive a crash: error {ctypes.get_last_error()}")
            return
        _job = job
    if not kernel.AssignProcessToJobObject(_job, int(child._handle)):
        logger.warning(f"Mistral may outlive a crash: error {ctypes.get_last_error()}")


class LocalChat:
    """Runs llama.cpp's server as a child process with the base model and LoRA adapter."""

    def __init__(self):
        self.process: Optional[subprocess.Popen] = None
        self.url = ""

    @property
    def server(self) -> Path:
        return _models("llama", "llama-server.exe" if sys.platform == "win32" else "llama-server")

    @property
    def base(self) -> Path:
        return _models("mistral", "mistral-7b-instruct-v0.2.Q4_K_M.gguf")

    @property
    def adapter(self) -> Path:
        return _models("mistral", "therapy-lora.gguf")

    def is_installed(self) -> bool:
        return all(path.is_file() for path in (self.server, self.base, self.adapter))

    @property
    def is_running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def start(self, context_tokens: int, timeout: float = 180.0) -> None:
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        self.url = f"http://127.0.0.1:{port}"
        command = [
            str(self.server), "--model", str(self.base), "--lora", str(self.adapter),
            "--host", "127.0.0.1", "--port", str(port),
            "--ctx-size", str(context_tokens), "--parallel", "1",
        ]
        if settings.LLAMA_GPU_LAYERS is not None:
            command += ["--n-gpu-layers", str(settings.LLAMA_GPU_LAYERS)]
        log = open(Path(settings.LOG_FILE).with_name("llama.log"), "w", encoding="utf-8")
        with log:
            self.process = subprocess.Popen(
                command, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        _tie_to_this_process(self.process)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if not self.is_running:
                raise RuntimeError("llama.cpp stopped while loading. See logs/llama.log")
            try:
                if requests.get(f"{self.url}/health", timeout=2).status_code == 200:
                    return
            except requests.RequestException:
                pass
            time.sleep(0.5)
        self.stop()
        raise RuntimeError("llama.cpp took too long to load")

    def complete(self, prompt: str, max_tokens: int, temperature: float, timeout: float) -> dict:
        response = requests.post(f"{self.url}/completion", timeout=timeout + 5, json={
            "prompt": prompt, "n_predict": max_tokens, "temperature": temperature,
            "top_p": 0.9, "repeat_penalty": 1.1, "stop": ["?", "\n\n", "[INST]", "</s>"], "cache_prompt": True, "t_max_predict_ms": int(timeout * 1000),
        })
        response.raise_for_status()
        result = response.json()
        if result.get("stopping_word") == "?":  # one question ends a turn; the server leaves the mark out
            result["content"] += "?"
        return result

    def stop(self) -> None:
        if self.is_running:
            self.process.terminate()
            try:
                self.process.wait(10)
            except subprocess.TimeoutExpired:
                self.process.kill()
        self.process = None


class LocalAnalyzer:
    """The fine-tuned T5 in 8 bits on the processor, so the graphics card is left to Mistral."""

    def __init__(self):
        self.model = None

    def load(self) -> bool:
        folder = _models("t5-analyzer")
        if not (folder / "model.bin").is_file():
            return False
        try:
            import ctranslate2
        except ImportError:
            logger.warning("Compact analyzer found, but ctranslate2 is not installed")
            return False
        self.model = ctranslate2.Translator(str(folder), device="cpu", compute_type="int8")
        return True

    def write(self, tokens: list) -> list:
        return self.model.translate_batch(
            [tokens], beam_size=settings.T5_NUM_BEAMS, no_repeat_ngram_size=2,
            max_decoding_length=settings.T5_MAX_LENGTH,
        )[0].hypotheses[0]


class LocalEars:
    """Speech to text on the processor."""

    def __init__(self):
        self.model = None
        self._lock = threading.Lock()

    def load(self) -> bool:
        folder = _models("whisper-small.en")
        if not (folder / "model.bin").is_file():
            return False
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            logger.warning("Speech model found, but faster-whisper is not installed")
            return False
        self.model = WhisperModel(str(folder), device="cpu", compute_type="int8",
                                  cpu_threads=max(4, (os.cpu_count() or 8) // 2))
        # The first use is much slower, so it happens before anyone is waiting
        import numpy as np
        list(self.model.transcribe(np.zeros(16000, np.float32), language="en", beam_size=1)[0])
        return True

    def transcribe(self, audio: bytes) -> str:
        with self._lock:
            segments, _ = self.model.transcribe(
                io.BytesIO(audio), language="en", beam_size=3, vad_filter=True,
                condition_on_previous_text=False,
            )
            # Whisper invents words for silence; those segments score as "no speech"
            return " ".join(
                s.text.strip() for s in segments if s.no_speech_prob < 0.6 or s.avg_logprob > -0.7
            ).strip()


class LocalVoice:
    """Text to speech on the processor, returned as MP3."""

    def __init__(self):
        self.model = None
        self._lock = threading.Lock()

    def load(self) -> bool:
        model, voices = _models("kokoro", "kokoro-v1.0.onnx"), _models("kokoro", "voices-v1.0.bin")
        if not (model.is_file() and voices.is_file()):
            return False
        try:
            import soundfile  # noqa: F401
            from kokoro_onnx import Kokoro
        except ImportError:
            logger.warning("Voice model found, but kokoro-onnx or soundfile is not installed")
            return False
        self.model = Kokoro(str(model), str(voices))
        self.speak("Hello. I am here, and I am listening.")  # the first use is slower
        return True

    def speak(self, text: str) -> bytes:
        import soundfile

        text = re.sub(r"[*_#`]+", "", text).strip()
        with self._lock:
            samples, rate = self.model.create(
                text, voice=settings.LOCAL_VOICE, speed=settings.LOCAL_VOICE_SPEED, lang="en-us"
            )
        out = io.BytesIO()
        soundfile.write(out, samples, rate, format="MP3")
        return out.getvalue()


async def try_load(service, label: str) -> bool:
    """Load a local model without ever stopping the server from starting."""
    try:
        loaded = await asyncio.to_thread(service.load)
    except Exception as e:
        logger.error(f"{label} could not be loaded: {e}")
        return False
    if loaded:
        logger.info(f"{label} runs on this computer")
    return loaded
