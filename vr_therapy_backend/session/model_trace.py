"""
Records which model did what in each session: how long it took, where it ran and
its result. Used by the headset's "models at work" display and by the research
export. The words people say are never stored here.
"""

import logging
import time
from contextvars import ContextVar
from typing import Any, Awaitable, Callable, Optional

from storage.database import db_manager

logger = logging.getLogger(__name__)

current_session: ContextVar[Optional[str]] = ContextVar("current_session", default=None)

LOCAL = "this computer"
CLOUD = "online service"
RULES = "written rules"
UNSURE = "not sure"  # the emotion reader named nothing
KEPT = "kept in memory"  # made earlier and reused; no model ran

# In the order they take part in a session
MODELS = {
    "ears": ("Speech recognition", "Whisper", "Turns your voice into words"),
    "emotion": ("Emotion", "RoBERTa, 32 feelings", "Names the feeling in each message"),
    "talk": ("Conversation", "Mistral 7B, fine-tuned", "Writes the reply"),
    "refine": ("Refinement", "DeepSeek", "Makes the reply gentler"),
    "voice": ("Voice", "Neural speech", "Speaks the reply"),
    "analysis": ("Understanding", "T5-large, fine-tuned", "Finds what is underneath"),
    "choice": ("Recommendation", "DeepSeek or rules", "Chooses where to take you"),
    "score": ("Progress score", "TextCNN or fixed scale", "Scores your answers"),
}


async def run(
    step: str, engine: str, work: Awaitable[Any],
    describe: Callable[[Any], tuple] = lambda _: (None, None),
) -> Any:
    """Await `work`, noting its time and (result, confidence). Errors pass through."""
    started = time.perf_counter()
    try:
        value = await work
    except Exception:
        await note(step, engine, time.perf_counter() - started, ok=False)
        raise
    seconds = time.perf_counter() - started
    result, confidence = describe(value)
    await note(step, engine, seconds, result, confidence)
    return value


async def note(
    step: str, engine: str, seconds: float, result: Optional[str] = None,
    confidence: Optional[float] = None, ok: bool = True,
) -> None:
    session_id = current_session.get()
    if not session_id:
        return
    try:
        await db_manager.add_model_run({
            "session_id": session_id, "step": step, "engine": engine,
            "milliseconds": round(seconds * 1000, 1), "result": result,
            "confidence": confidence, "ok": ok,
        })
    except Exception as e:  # measuring must never break a session
        logger.warning(f"Model run not recorded: {type(e).__name__}")


async def summary(session_id: str) -> list:
    """Every model with what it did in this session, for display."""
    runs = await db_manager.get_model_runs(session_id)
    found = []
    for step, (title, model, role) in MODELS.items():
        mine = [r for r in runs if r["step"] == step]
        good = [r for r in mine if r["ok"]]
        good = [r for r in good if r["engine"] != KEPT] or good
        last = good[-1] if good else None
        named = [r for r in good if r["result"] != UNSURE]
        if step == "emotion" and named:  # of all the messages, the feeling it was surest of
            last = max(named, key=lambda r: r["confidence"] or 0)
        found.append({
            "step": step, "title": title, "model": model, "role": role,
            "calls": len(mine), "failures": sum(not r["ok"] for r in mine),
            "average_ms": round(sum(r["milliseconds"] for r in good) / len(good), 1) if good else 0,
            "engine": last["engine"] if last else "",
            "result": (last["result"] or "") if last else "",
            "confidence": (last["confidence"] or 0) if last else 0,
        })
    return found
