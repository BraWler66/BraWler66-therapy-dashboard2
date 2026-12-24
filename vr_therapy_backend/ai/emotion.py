"""RoBERTa: names the feeling in a message, or nothing when unsure."""

import asyncio
import json
import logging
import threading
import time
from typing import Any, Dict, List

import numpy as np
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from ai.base import ServiceUnavailable, _aux_device, _running_average
from config import settings

logger = logging.getLogger(__name__)


class EmotionReaderService:
    """
    Fine-tuned RoBERTa that reads 32 feelings in 8 groups. It names the feeling
    when it is sure, the group when only that is clear, and otherwise nothing.
    """

    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.labels: List[str] = []
        self.groups: List[str] = []
        self.is_loaded = False
        self.device = "cpu"
        self.stats = {"total_messages": 0, "average_inference_time": 0.0}
        self._lock = threading.Lock()

    async def load_model(self):
        await asyncio.to_thread(self._load)

    def _load(self):
        path = settings.EMOTION_MODEL_PATH
        self.device = _aux_device()
        self.tokenizer = AutoTokenizer.from_pretrained(path)
        self.model = AutoModelForSequenceClassification.from_pretrained(path)
        self.model.to(self.device).eval()
        with open(f"{path}/groups.json", "r", encoding="utf-8") as f:
            groups = json.load(f)
        self.labels = [self.model.config.id2label[i] for i in range(self.model.config.num_labels)]
        self.groups = [groups[label] for label in self.labels]
        with torch.no_grad():  # the first use is slower
            self.model(**self.tokenizer("Hello", return_tensors="pt").to(self.device))
        self.is_loaded = True
        logger.info(f"Emotion reader loaded successfully on {self.device}")

    async def tag_with_confidence(self, text: str) -> tuple:
        """Return (feeling or group, confidence). The name is empty when unsure."""
        if not self.is_loaded:
            raise ServiceUnavailable("Emotion reader is not loaded")
        return await asyncio.to_thread(self._predict, text)

    def _predict(self, text: str) -> tuple:
        with self._lock:
            started = time.time()
            inputs = self.tokenizer(
                text, return_tensors="pt", truncation=True, max_length=256
            ).to(self.device)
            with torch.no_grad():
                probs = torch.softmax(self.model(**inputs).logits, dim=1).cpu().numpy()[0]
            _running_average(
                self.stats, "average_inference_time", "total_messages", time.time() - started
            )
            return self._name(probs)

    def _name(self, probs) -> tuple:
        totals: Dict[str, float] = {}
        for group, p in zip(self.groups, probs):
            totals[group] = totals.get(group, 0.0) + float(p)
        group = max(totals, key=totals.get)
        if group == "positive" and totals[group] < settings.EMOTION_PLEASANT_THRESHOLD:
            return "", min(totals[group], 1.0)
        best = int(np.argmax(probs))
        if probs[best] >= settings.EMOTION_THRESHOLD:
            return self.labels[best], float(probs[best])
        return (group if totals[group] >= settings.EMOTION_THRESHOLD else ""), min(totals[group], 1.0)

    async def tag_message(self, text: str) -> List[str]:
        """Return the tag as a list, empty when the model is not confident enough."""
        tag, _ = await self.tag_with_confidence(text)
        return [tag] if tag else []

    def check_health(self) -> bool:
        return self.is_loaded and self.model is not None

    def get_stats(self) -> Dict[str, Any]:
        return {"is_loaded": self.is_loaded, "device": self.device, **self.stats}

    async def cleanup(self):
        self.model = None
        self.tokenizer = None
        self.is_loaded = False
