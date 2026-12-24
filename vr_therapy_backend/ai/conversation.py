"""Mistral 7B with the project's LoRA adapter: writes Noor's replies."""

import asyncio
import logging
import os
import re
import threading
import time
import unicodedata
from typing import Any, Dict, List, Optional

import torch
from huggingface_hub import snapshot_download
from transformers import AutoModelForCausalLM, AutoTokenizer

from ai.base import ServiceUnavailable, _running_average
from ai.local_models import LocalChat
from config import settings

logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """You are a compassionate AI therapy assistant helping users in a VR environment.
Your role is to provide empathetic, supportive responses that help users explore their feelings and thoughts.
Be warm, understanding, and encouraging. Keep responses concise but meaningful.
You are not a doctor: never diagnose, and never give advice about medication."""


# Noor is an AI and must never say that it has lived through something itself
CLAIMS_A_LIFE = re.compile(
    r"\bI(?:['\u2019]ve| have)(?: \w+ly| also| too)? (?:had|felt|experienced|struggled|suffered|gone through|been through|been there)\b"
    r"|\bwhen I was\b|\bI(?: also| too)? (?:felt|struggled|suffered|went through|used to)\b"
    r"|\bI know (?:exactly )?how (?:you feel|that feels|it feels)\b"
    r"|\bmy (?:own|mother|father|mom|dad|parents|family|friends?|wife|husband|childhood|therapist)\b"
    r"|\bas a (?:human|person|doctor|therapist|psychologist),? I\b", re.IGNORECASE)


def one_thought(text: str, max_words: int = 45) -> str:
    """
    Cut a draft to what a person would say in one turn. The fine-tuned model does
    not know when to stop: it repeats itself, asks question after question and
    leaves half symbols where its training data had emoji.
    """
    text = "".join(
        "\ufffd" if c == "\ufffd" or unicodedata.category(c) in ("So", "Cs", "Co", "Cn") else c
        for c in text
    )
    # A symbol often stands where a sentence ends
    text = re.sub(r"(?<=\w)\s*\ufffd+\s*(?=[A-Z])", ". ", text).replace("\ufffd", "")
    text = text.strip().split("\n\n")[0]
    text = re.split(r"\s1[.)]\s", text)[0]  # nobody speaks in numbered lists
    said: List[str] = []
    words = 0
    for sentence in re.findall(r"[^.!?]+(?:[.!?]+[\"\u201d')]*|$)", " ".join(text.split())):
        sentence = sentence.strip()
        finished = sentence.rstrip("\"\u201d')")[-1:] in (".", "!", "?")
        size = len(sentence.split())
        if not sentence or CLAIMS_A_LIFE.search(sentence) or sentence.lower() in (s.lower() for s in said):
            continue
        if said and (not finished or words + size > max_words):
            break
        said.append(sentence)
        words += size
        if finished and sentence.rstrip("\"\u201d')").endswith("?"):
            break  # one question, then listen
    return " ".join(said)


class MistralService:
    """
    Mistral 7B (4-bit) with the fine-tuned LoRA adapter. Runs through llama.cpp
    when its files are installed, which fits a 6 GB GPU, or else through PyTorch.
    """

    MAX_PROMPT_TOKENS = 2048

    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.local = LocalChat()
        self.is_loaded = False
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.stats = {
            "total_requests": 0,
            "total_tokens": 0,
            "total_errors": 0,
            "average_inference_time": 0.0,
            "last_error": None
        }
        self._lock = threading.Lock()  # one generation at a time on the GPU

    async def load_model(self):
        if not settings.LOAD_MISTRAL:
            raise ServiceUnavailable("Mistral is turned off (LOAD_MISTRAL=false)")
        if self.local.is_installed():
            await asyncio.to_thread(self._load_local)
            return
        if not torch.cuda.is_available():
            raise ServiceUnavailable("Mistral needs a CUDA GPU and none was found")
        await asyncio.to_thread(self._load)

    def _load_local(self):
        self.tokenizer = AutoTokenizer.from_pretrained(settings.MISTRAL_MODEL_PATH)
        self.local.start(self.MAX_PROMPT_TOKENS + settings.MISTRAL_MAX_TOKENS + 64)
        # The first reply is much slower, so it happens before anyone is waiting
        prompt = self._build_prompt("Hello", [])
        self.local.complete(prompt.removeprefix(self.tokenizer.bos_token), 8, 0.1, 60)
        self.is_loaded = True
        logger.info("Mistral 7B + LoRA runs on this computer through llama.cpp")

    def _load(self):
        from peft import PeftModel
        from transformers import BitsAndBytesConfig

        # The adapter folder ships the tokenizer it was trained with
        self.tokenizer = AutoTokenizer.from_pretrained(settings.MISTRAL_MODEL_PATH)
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        logger.info("Loading base Mistral 7B model with 4-bit quantization...")
        try:
            base_path = snapshot_download(settings.MISTRAL_BASE_MODEL, local_files_only=True) \
                if not os.path.isdir(settings.MISTRAL_BASE_MODEL) else settings.MISTRAL_BASE_MODEL
        except Exception:
            # Never start a 14 GB download as a side effect of starting the server
            raise ServiceUnavailable(
                f"The base model {settings.MISTRAL_BASE_MODEL} is not on this computer. Download "
                "it once, then set MISTRAL_BASE_MODEL to its folder"
            ) from None
        base_model = AutoModelForCausalLM.from_pretrained(
            base_path,
            quantization_config=BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_use_double_quant=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.float16
            ),
            device_map="auto"
        )
        logger.info("Loading LoRA adapter...")
        self.model = PeftModel.from_pretrained(
            base_model, settings.MISTRAL_MODEL_PATH, is_trainable=False
        )
        self.model.eval()
        self.is_loaded = True
        logger.info("Mistral 7B + LoRA loaded successfully")

    async def generate_response(
        self,
        user_message: str,
        conversation_history: List[Dict[str, Any]],
        max_new_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        timeout: float = 150.0
    ) -> str:
        """
        Reply to user_message given the earlier messages. The history may or may
        not already end with user_message. Generation stops at `timeout` seconds
        and returns what was produced so far.
        """
        if not self.is_loaded or (self.model is None and not self.local.is_running):
            raise ServiceUnavailable("Mistral model is not loaded")
        try:
            return await asyncio.to_thread(
                self._generate, user_message, conversation_history,
                max_new_tokens or settings.MISTRAL_MAX_TOKENS,
                settings.MISTRAL_TEMPERATURE if temperature is None else temperature,
                timeout
            )
        except Exception as e:
            self.stats["total_errors"] += 1
            self.stats["last_error"] = type(e).__name__
            logger.error(f"Mistral generation failed: {e}")
            raise

    def _generate(self, user_message, history, max_new_tokens, temperature, timeout) -> str:
        with self._lock:
            started = time.time()
            prompt = self._build_prompt(user_message, history)
            if self.model is None:
                return self._generate_local(prompt, max_new_tokens, temperature, timeout, started)
            # The chat template already adds the start token
            inputs = self.tokenizer(
                prompt, return_tensors="pt", add_special_tokens=False
            ).to(self.model.device)
            input_tokens = inputs["input_ids"].shape[1]

            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=max_new_tokens,
                    temperature=temperature,
                    do_sample=True,
                    top_p=0.9,
                    max_time=timeout,
                    pad_token_id=self.tokenizer.pad_token_id,
                    eos_token_id=self.tokenizer.eos_token_id
                )
            new_tokens = outputs[0][input_tokens:]
            response = one_thought(self.tokenizer.decode(new_tokens, skip_special_tokens=True))
            if not response:
                raise RuntimeError("Mistral returned an empty response")

            elapsed = time.time() - started
            self.stats["total_tokens"] += len(new_tokens)
            _running_average(self.stats, "average_inference_time", "total_requests", elapsed)
            logger.info(
                f"Mistral generated {len(new_tokens)} tokens from {input_tokens} in {elapsed:.1f}s"
            )
            return response

    def _generate_local(self, prompt, max_new_tokens, temperature, timeout, started) -> str:
        # llama.cpp adds the start token itself
        result = self.local.complete(
            prompt.removeprefix(self.tokenizer.bos_token), max_new_tokens, temperature, timeout
        )
        response = one_thought(result["content"])
        if not response:
            raise RuntimeError("Mistral returned an empty response")
        elapsed = time.time() - started
        self.stats["total_tokens"] += result.get("tokens_predicted", 0)
        _running_average(self.stats, "average_inference_time", "total_requests", elapsed)
        logger.info(f"Mistral generated {result.get('tokens_predicted')} tokens in {elapsed:.1f}s")
        return response

    @staticmethod
    def _merge_turns(user_message: str, history: List[Dict[str, Any]]) -> List[Dict[str, str]]:
        """Build strictly alternating turns that end with user_message."""
        turns: List[Dict[str, str]] = []
        for msg in history:
            role = (msg.get("role") or "").lower()
            content = (msg.get("content") or "").strip()
            if role not in ("user", "assistant") or not content:
                continue
            if turns and turns[-1]["role"] == role:
                turns[-1]["content"] += "\n" + content
            else:
                turns.append({"role": role, "content": content})

        already_last = (
            history and history[-1].get("role") == "user"
            and (history[-1].get("content") or "").strip() == user_message.strip()
        )
        if not already_last:
            if turns and turns[-1]["role"] == "user":
                turns[-1]["content"] += "\n" + user_message
            else:
                turns.append({"role": "user", "content": user_message})
        return turns

    def _build_prompt(self, user_message: str, history: List[Dict[str, Any]]) -> str:
        """Render the prompt, dropping the oldest turns when it is too long."""
        turns = self._merge_turns(user_message, history)[-11:]
        while True:
            if turns[0]["role"] == "assistant":
                turns = turns[1:]
            # Mistral has no system role, so the instructions open the first user turn
            messages = [dict(t) for t in turns]
            messages[0]["content"] = f"{SYSTEM_PROMPT}\n\n{messages[0]['content']}"
            prompt = self.tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
            length = len(self.tokenizer(prompt, add_special_tokens=False)["input_ids"])
            if length <= self.MAX_PROMPT_TOKENS or len(turns) <= 1:
                return prompt
            turns = turns[2:]

    def check_health(self) -> Dict[str, Any]:
        return {
            "is_loaded": self.is_loaded,
            "device": self.device,
            "model_available": self.model is not None or self.local.is_running,
            "tokenizer_available": self.tokenizer is not None
        }

    def get_stats(self) -> Dict[str, Any]:
        return {"is_loaded": self.is_loaded, "device": self.device, **self.stats}

    async def cleanup(self):
        await asyncio.to_thread(self.local.stop)
        self.model = None
        self.tokenizer = None
        self.is_loaded = False
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
