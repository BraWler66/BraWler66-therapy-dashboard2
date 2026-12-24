"""T5-large: finds the underlying cause and writes a summary."""

import asyncio
import logging
import threading
import time
from typing import Any, Dict, List

import torch
from transformers import AutoTokenizer, T5ForConditionalGeneration

from ai.base import ServiceUnavailable, _aux_device, _running_average
from ai.local_models import LocalAnalyzer
from ai.model_loading import load_streamed
from config import settings

logger = logging.getLogger(__name__)


class T5AnalyzerService:
    """T5-large model that extracts the underlying cause and a summary"""

    MAX_INPUT_TOKENS = 512
    PROMPT_PREFIX = "identify underlying cause: "

    def __init__(self):
        self.model = None
        self.local = LocalAnalyzer()
        self.tokenizer = None
        self.is_loaded = False
        self.device = "cpu"
        self.stats = {"total_analyses": 0, "average_inference_time": 0.0}
        self._lock = threading.Lock()

    async def load_model(self):
        await asyncio.to_thread(self._load)

    def _load(self):
        self.tokenizer = AutoTokenizer.from_pretrained(settings.T5_MODEL_PATH)
        # BERT has already loaded, so follow it rather than measuring again
        from ai import emotion_service  # here, because ai loads this file too

        self.device = emotion_service.device if emotion_service.is_loaded else _aux_device()
        if self.device == "cpu" and self.local.load():
            self.is_loaded = True
            logger.info("T5 analyzer loaded in 8 bits on the processor")
            return
        self.model = load_streamed(
            T5ForConditionalGeneration, settings.T5_MODEL_PATH, self.device,
            torch.float16 if self.device == "cuda" else torch.float32
        )
        self.is_loaded = True
        logger.info(f"T5 analyzer loaded successfully on {self.device}")

    async def analyze_conversation(self, conversation: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Return underlying_cause, conversation_summary and aggregated_therapy_tags.
        Messages are dicts with 'role', 'content' and optional 'tags'.
        """
        if not self.is_loaded:
            raise ServiceUnavailable("T5 analyzer is not loaded")
        parsed = await asyncio.to_thread(self._analyze, conversation)
        return {**parsed, "aggregated_therapy_tags": self._aggregate_tags(conversation)}

    def _analyze(self, conversation: List[Dict[str, Any]]) -> Dict[str, str]:
        with self._lock:
            started = time.time()
            text = self.PROMPT_PREFIX + self._format_conversation(conversation)
            result = self._write_local(text) if self.local.model else self._write(text)
            elapsed = time.time() - started
            _running_average(self.stats, "average_inference_time", "total_analyses", elapsed)
            logger.info(f"T5 analyzed {len(conversation)} messages in {elapsed:.1f}s")
            return self._parse_output(result)

    def _write_local(self, text: str) -> str:
        ids = self.tokenizer(text, truncation=True, max_length=self.MAX_INPUT_TOKENS)["input_ids"]
        written = self.local.write(self.tokenizer.convert_ids_to_tokens(ids))
        return self.tokenizer.decode(
            self.tokenizer.convert_tokens_to_ids(written), skip_special_tokens=True
        )

    def _write(self, text: str) -> str:
        inputs = self.tokenizer(
            text,
            return_tensors="pt", truncation=True, max_length=self.MAX_INPUT_TOKENS
        ).to(self.device)
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_length=settings.T5_MAX_LENGTH,
                num_beams=settings.T5_NUM_BEAMS,
                early_stopping=True,
                no_repeat_ngram_size=2,
                use_cache=True  # saved as off after training; same words, about six times faster
            )
        return self.tokenizer.decode(outputs[0], skip_special_tokens=True)

    def _format_conversation(self, conversation: List[Dict[str, Any]]) -> str:
        """
        Format messages as in training. The "therapy_tags:" line must be present
        even when empty. Older messages are dropped first, so the most recent
        ones always fit in the model's input.
        """
        budget = self.MAX_INPUT_TOKENS - 16  # room for the prefix and end token
        parts: List[str] = []
        for msg in reversed(conversation):
            content = (msg.get("content") or "").strip()
            if not content:
                continue
            tag = (msg.get("tags") or [""])[0]
            part = f"{msg.get('role', 'user')}: {content}\ntherapy_tags: {tag}"
            size = len(self.tokenizer(part, add_special_tokens=False)["input_ids"])
            if parts and size > budget:
                break
            parts.append(part)
            budget -= size
        return "\n\n".join(reversed(parts))

    @staticmethod
    def _parse_output(output: str) -> Dict[str, str]:
        """Split "underlying_cause: ... conversation_summary: ..." (any case)."""
        text = output.strip()
        lower = text.lower()
        cause_key, summary_key = "underlying_cause:", "conversation_summary:"
        cause_at, summary_at = lower.find(cause_key), lower.find(summary_key)

        cause = summary = ""
        if cause_at >= 0:
            end = summary_at if summary_at > cause_at else len(text)
            cause = text[cause_at + len(cause_key):end].strip(" ,;")
        if summary_at >= 0:
            end = cause_at if cause_at > summary_at else len(text)
            summary = text[summary_at + len(summary_key):end].strip(" ,;")
        if cause_at < 0 and summary_at < 0:
            summary = text
        return {
            "underlying_cause": cause or "Multiple concerns discussed",
            "conversation_summary": summary or cause
        }

    def _aggregate_tags(self, conversation: List[Dict[str, Any]]) -> List[str]:
        """
        Aggregate all unique therapy tags from conversation
        
        Args:
            conversation: List of messages with optional 'tags' field
        
        Returns:
            Sorted list of unique tags
        """
        all_tags = set()
        
        for msg in conversation:
            tags = msg.get("tags", [])
            if tags:
                all_tags.update(tags)
        
        return sorted(list(all_tags))
    
    def check_health(self) -> bool:
        """Check if service is ready"""
        return self.is_loaded and (self.model is not None or self.local.model is not None)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get service statistics"""
        return {
            "is_loaded": self.is_loaded,
            "device": self.device,
            **self.stats
        }
    
    async def cleanup(self):
        self.model = None
        self.tokenizer = None
        self.is_loaded = False
