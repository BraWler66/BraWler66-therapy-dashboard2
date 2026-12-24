"""
Therapy pipeline shared by the VR and web endpoints:
message -> safety check -> tagging -> reply, then tagging -> analysis -> explanation.
"""

import logging
import re
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, UploadFile

from session import safety
from session import model_trace as trace
from config import settings
from storage.database import db_manager
from ai import (
    SYSTEM_PROMPT, emotion_service, deepseek_service,
    mistral_service, t5_analyzer_service, whisper_service
)

logger = logging.getLogger(__name__)

NEUTRAL_TAG = "neutral"

# Replies for when no language model is available, chosen by the detected emotion.
_SAFE_REPLIES = [
    ({"anxiety", "anxious", "apprehensive", "afraid", "stress", "uncertainty", "terrified"}, [
        "That sounds like a lot of pressure to carry. When the worry is at its strongest, where do you notice it in your body?",
        "Let us slow this down together. Breathe in for four seconds, and out for six. What is the one part of this that worries you most?",
        "It makes sense that you feel on edge. What would have to change this week for it to feel a little lighter?",
    ]),
    ({"depression", "depressed", "sadness", "sad", "devastated", "disappointed", "grief-and-loss", "grief", "sentimental", "lonely", "loneliness"}, [
        "I am sorry it feels this heavy. You do not have to explain it perfectly. When did you first notice it?",
        "Thank you for trusting me with that. Is there anyone who knows you have been feeling this way?",
        "Some days just getting through is an effort. What is one small thing that has helped, even briefly?",
    ]),
    ({"anger", "angry", "anger-management", "annoyed", "furious", "jealous", "disgusted"}, [
        "Something important to you was crossed there. What felt most unfair about it?",
        "That frustration is telling you something. If it could speak plainly, what would it ask for?",
    ]),
    ({"self_esteem", "self-esteem", "shame", "ashamed", "embarrassed", "guilty"}, [
        "You are speaking about yourself very harshly. Would you say the same to a friend in your place?",
        "That is a painful thing to believe about yourself. Where do you think that belief began?",
    ]),
    ({"sleep-improvement"}, [
        "Poor sleep makes everything harder. What is usually on your mind when you lie awake?",
    ]),
    ({"workplace-relationships", "relationships", "relationship-dissolution", "family-conflict", "marriage", "parenting", "intimacy", "domestic-violence"}, [
        "It sounds as if this relationship takes a lot out of you. What do you wish they understood?",
        "What happens inside you just before one of those difficult moments?",
    ]),
]
_SAFE_GENERAL = [
    "Thank you for telling me that. What has been taking up the most space in your mind?",
    "I am listening. How has this been affecting your days?",
    "Take your time. What feels hardest to say about it?",
    "I hear you. If this were a little better by next week, what would be the first sign?",
    "That helps me understand. What have you already tried?",
]


def safe_mode_reply(tags: List[str], history: List[Dict[str, Any]]) -> str:
    """A supportive reply that fits the detected emotion and was not used yet."""
    used = {m["content"] for m in history if m["role"] == "assistant"}
    fitting = [r for topics, replies in _SAFE_REPLIES if topics & set(tags) for r in replies]
    for reply in fitting + _SAFE_GENERAL:
        if reply not in used:
            return reply
    turn = sum(1 for m in history if m["role"] == "user")
    return _SAFE_GENERAL[turn % len(_SAFE_GENERAL)]


_PII = [
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "[email]"),
    (re.compile(r"\b\d{5}-?\d{7}-?\d\b"), "[id number]"),
    (re.compile(r"(?<!\w)\+?\d[\d\s-]{8,14}\d\b"), "[phone]"),
]


def redact_pii(text: str) -> str:
    """Remove emails, national ID numbers and phone numbers before storage."""
    for pattern, replacement in _PII:
        text = pattern.sub(replacement, text)
    return text


# ========================= SESSION CHECKS =========================

async def require_session(session_id: str) -> Dict[str, Any]:
    session = await db_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    trace.current_session.set(session_id)
    return session


async def require_active_vr_session(session_id: str) -> Dict[str, Any]:
    """Return a VR session that can still take messages, enforcing the time limit."""
    session = await require_session(session_id)
    if session.get("status") != "active":
        raise HTTPException(status_code=410, detail="Session has ended")
    age = datetime.utcnow() - datetime.fromisoformat(session["start_time"])
    if age > timedelta(minutes=settings.MAX_SESSION_DURATION_MINUTES):
        await db_manager.end_session(session_id)
        raise HTTPException(status_code=410, detail="Session time limit reached")
    return session


_busy_sessions = set()


@contextmanager
def exclusive_turn(session_id: str):
    """Allow one message at a time per session."""
    if session_id in _busy_sessions:
        raise HTTPException(
            status_code=409, detail="The previous message is still being processed"
        )
    _busy_sessions.add(session_id)
    try:
        yield
    finally:
        _busy_sessions.discard(session_id)


# ========================= CONVERSATION =========================

async def transcribe_upload(audio: UploadFile) -> str:
    """Validate and transcribe an upload. The audio itself is never stored."""
    limit = settings.MAX_AUDIO_MB * 1024 * 1024
    data = await audio.read(limit + 1)
    if not data:
        raise HTTPException(status_code=400, detail="Audio file is empty")
    if len(data) > limit:
        raise HTTPException(
            status_code=413, detail=f"Audio too large (max {settings.MAX_AUDIO_MB}MB)"
        )
    text = await trace.run(
        "ears", trace.CLOUD if settings.OPENAI_API_KEY else trace.LOCAL,
        whisper_service.transcribe(
            data,
            filename=audio.filename or "audio.wav",
            content_type=audio.content_type or "audio/wav",
        ),
        lambda t: (f"{len(t.split())} words", None),
    )
    return text.strip()


async def _generate_reply(
    message: str, history: List[Dict[str, Any]], tags: List[str]
) -> Tuple[str, bool]:
    """Return (reply, safe_mode). Falls back Mistral -> DeepSeek -> fixed reply."""
    try:
        draft = await trace.run(
            "talk", trace.LOCAL, mistral_service.generate_response(message, history),
            lambda t: (f"{len(t.split())} words", None),
        )
    except Exception as e:
        logger.warning(f"Safe Mode: Mistral unavailable ({type(e).__name__})")
    else:
        if not deepseek_service.is_initialized:
            return draft, False
        return await trace.run("refine", trace.CLOUD, deepseek_service.refine_response(
            draft, message, tags=tags, conversation_history=history
        )), False
    try:
        return await trace.run(
            "talk", trace.CLOUD,
            deepseek_service.generate_reply(message, history, SYSTEM_PROMPT),
            lambda t: (f"{len(t.split())} words", None),
        ), True
    except Exception as e:
        logger.warning(f"Safe Mode: DeepSeek unavailable ({type(e).__name__})")
    await trace.note("talk", trace.RULES, 0, "prepared reply")
    return safe_mode_reply(tags, history), True


async def _tag_text(text: str) -> Tuple[List[str], Optional[float]]:
    """Return (tags, confidence). Tagging problems never stop a session."""
    try:
        tag, confidence = await trace.run(
            "emotion", trace.LOCAL, emotion_service.tag_with_confidence(text),
            lambda found: (found[0] or trace.UNSURE, round(found[1], 3) if found[0] else None),
        )
    except Exception as e:
        logger.warning(f"Tagging unavailable: {type(e).__name__}")
        return [], None
    return [tag] if tag else [], round(confidence, 3)


async def process_message(session: Dict[str, Any], text: str) -> Dict[str, Any]:
    """
    Answer one user message and store both sides together. Nothing is stored if
    a step fails, so a retry starts clean.
    """
    session_id = session["session_id"]
    trace.current_session.set(session_id)
    history = session.get("conversation") or []
    message = redact_pii(text.strip())
    # /transcribe has already stored this message when it is followed by /respond
    already_stored = bool(
        history and history[-1]["role"] == "user" and history[-1]["content"] == message
    )

    category = safety.detect_risk(text)
    tags: List[str] = []
    safe_mode = False
    if category:
        await db_manager.flag_session_risk(session_id, category)
        logger.critical(f"Emergency escalation ({category}) in session {session_id}")
        reply = safety.safety_message(category)
    else:
        tags, _ = await _tag_text(message)
        reply, safe_mode = await _generate_reply(message, history, tags)

    new_messages = [] if already_stored else [
        {"role": "user", "content": message, "tags": tags}
    ]
    new_messages.append({"role": "assistant", "content": reply, "tags": []})
    await db_manager.add_conversation_messages(session_id, new_messages)

    return {
        "response": reply,
        "crisis": bool(category),
        "safe_mode": safe_mode,
        "conversation_count": len(history) + len(new_messages),
    }


# ========================= ANALYSIS =========================

async def tag_session(session: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Tag every user message, save the result and return the tagged messages."""
    trace.current_session.set(session["session_id"])
    conversation = session.get("conversation") or []
    tagged = []
    for message in conversation:
        if message["role"] == "user":
            message["tags"], message["tag_confidence"] = await _tag_text(message["content"])
            tagged.append(message)
    await db_manager.save_message_tags(session["session_id"], conversation)
    return tagged


def _explain(analysis: Dict[str, Any], conversation: List[Dict[str, Any]]) -> str:
    """Plain-language reasons for the analysis, quoting the evidence used (XAI)."""
    evidence: Dict[str, Tuple[float, str]] = {}
    for message in conversation:
        if message["role"] != "user":
            continue
        for tag in message.get("tags") or []:
            confidence = message.get("tag_confidence") or 0.0
            if tag not in evidence or confidence > evidence[tag][0]:
                evidence[tag] = (confidence, message["content"])

    strongest = sorted(evidence.items(), key=lambda item: -item[1][0])[:3]
    lines = [f"Main concern identified: {analysis['underlying_cause']}."]
    for tag, (confidence, quote) in strongest:
        quote = quote if len(quote) <= 120 else quote[:117].rstrip() + "..."
        lines.append(
            f'"{tag.replace("_", " ").replace("-", " ")}" was detected with '
            f'{confidence:.0%} confidence because you said: "{quote}".'
        )
    if not strongest:
        lines.append("No single emotion was detected with enough confidence to highlight.")
    lines.append("This is an automated summary to support reflection, not a diagnosis.")
    return " ".join(line.replace("..", ".") if line.endswith("..") else line for line in lines)


async def analyze_session(session: Dict[str, Any], extra: Optional[Dict] = None) -> Dict[str, Any]:
    """Run T5 on the tagged conversation, add the explanation, and save both."""
    trace.current_session.set(session["session_id"])
    conversation = session.get("conversation") or []
    if not any(m["role"] == "user" for m in conversation):
        # No speech: continue with neutral values (TC-07)
        analysis = {
            "underlying_cause": "Not enough conversation to identify a cause",
            "conversation_summary": "The user did not say anything during this session.",
            "aggregated_therapy_tags": [NEUTRAL_TAG],
            "fallback": True,
        }
    else:
        try:
            analysis = await trace.run(
                "analysis", trace.LOCAL, t5_analyzer_service.analyze_conversation(conversation),
                lambda a: (f"{len(a['aggregated_therapy_tags'])} themes", None),
            )
            analysis["fallback"] = False
        except Exception as e:
            # Analyzer failure: continue with a safe default (TC-08)
            logger.error(f"T5 analysis failed, using fallback summary: {e}")
            tags = sorted({t for m in conversation for t in (m.get("tags") or [])})
            topics = ", ".join(tags) if tags else "general wellbeing"
            analysis = {
                "underlying_cause": "Could not be determined automatically",
                "conversation_summary": f"The conversation touched on: {topics}.",
                "aggregated_therapy_tags": tags or [NEUTRAL_TAG],
                "fallback": True,
            }
    analysis["xai_summary"] = _explain(analysis, conversation)
    analysis["timestamp"] = datetime.utcnow().isoformat()

    # Catch risk in messages stored before the check existed or via /transcribe
    category = safety.scan_conversation(conversation)
    if category and not session.get("safety"):
        await db_manager.flag_session_risk(session["session_id"], category)
    await db_manager.update_session(
        session["session_id"], {"analysis": analysis, **(extra or {})}
    )
    return analysis


def build_progress(user_id: str, sessions: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Improvement history across sessions, oldest first (FR-03)."""
    history = []
    for session in reversed(sessions):
        result = session.get("post_questionnaire") or {}
        if result.get("final_score") is None:
            continue
        history.append({
            "session_id": session["session_id"],
            "date": session["start_time"],
            "final_score": result["final_score"],
            "improvement_score": round(result["final_score"] / 100, 4),
            "outcome": result.get("outcome"),
        })
    scores = [h["final_score"] for h in history]
    return {
        "user_id": user_id,
        "sessions_scored": len(scores),
        "average_score": round(sum(scores) / len(scores), 2) if scores else None,
        "change_since_first": round(scores[-1] - scores[0], 2) if len(scores) > 1 else None,
        "history": history,
    }
