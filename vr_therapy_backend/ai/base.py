"""Shared by all the models."""

import time
from typing import Any, Dict

import torch

from config import settings


class ServiceUnavailable(Exception):
    """A model or external API needed for this step is not available."""


def _aux_device() -> str:
    """
    Device for RoBERTa, T5 and the CNN. Called as each one loads, after Mistral has
    taken its share, so they use the GPU only if there is room left.
    """
    if settings.AUX_MODEL_DEVICE in ("cpu", "cuda"):
        return settings.AUX_MODEL_DEVICE
    if not torch.cuda.is_available():
        return "cpu"
    free, total = torch.cuda.mem_get_info()
    # Windows reports memory that llama.cpp is using as free, and sharing a small
    # card makes every reply many times slower
    from ai import mistral_service  # here, because ai loads this file first

    if mistral_service.local.is_running and total < 10 * 1024 ** 3:
        return "cpu"
    free_gb = free / 1024 ** 3
    return "cuda" if free_gb >= 3.5 else "cpu"


def _running_average(stats: Dict[str, Any], key: str, count_key: str, value: float) -> None:
    stats[count_key] += 1
    n = stats[count_key]
    stats[key] = (stats[key] * (n - 1) + value) / n


class RetriesLocal:
    """
    A local model can fail to load while the computer is short of memory. Try again
    later instead of staying off until the next restart.
    """
    RETRY_SECONDS = 20
    _tried = 0.0

    async def ready(self) -> bool:
        if not self.is_initialized and not self.api_key and time.monotonic() - self._tried > self.RETRY_SECONDS:
            self._tried = time.monotonic()
            await self.initialize()
        return self.is_initialized
