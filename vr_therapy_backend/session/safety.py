"""
Emergency escalation (UC-08) and voice exit commands (UC-05).

High-risk language is matched with fixed patterns rather than a model, so the
check is predictable, needs no network and still works in Safe Mode. It is
deliberately over-cautious: a needless safety message is acceptable, a missed
one is not. It is not a clinical risk assessment.
"""

import re
from typing import Any, Dict, List, Optional

from config import settings

_PATTERNS = {
    "suicide": [
        r"\bsuicid\w*",
        r"\b(kill|hang|shoot|drown)(ing)? (my ?self|me please)\b",
        r"\b(end|ending|take|taking) my (own )?life\b",
        r"\bend(ing)? it all\b",
        r"\b(want|wanna|wants|wish|going|gonna|ready|plan|planning|hope) (to )?(die|be dead|i was dead|i were dead)\b",
        r"\bwish i (was|were) (dead|never born)\b",
        r"\bbetter off (dead|without me)\b",
        r"\b(don'?t|do not|dont|no longer|not) (want|wanna) (to )?(live|be alive|exist|wake up)\b",
        r"\b(no|not any) reason (left )?(to live|for living)\b",
        r"\b(can'?t|cannot|cant) go on (living|anymore|any more|like this)\b",
        r"\bjump(ing)? off (a|the) (bridge|building|roof)\b",
        # Roman Urdu
        r"\bkh?ud ?k(u|o)shi\b",
        r"\bmarna ch(aa?)h?(ta|ti)\b",
        r"\b(jee?na|zinda rehna) nah?i(n)? ch(aa?)h?(ta|ti)\b",
    ],
    "self_harm": [
        r"\bself[- ]?harm\w*",
        r"\b(hurt|hurting|harm|harming|cut|cutting|burn|burning|starve|starving) my ?self\b",
        r"\b(overdos\w+)\b",
        r"\btake all (my|the|these|those) (pills|tablets|medicine|medication)\b",
    ],
    "harm_to_others": [
        r"\b(want|wanna|going|gonna|plan|planning) (to )?(kill|murder|stab|shoot) "
        r"(him|her|them|someone|somebody|people|everyone|my \w+)\b",
    ],
    "immediate_danger": [
        r"\b(is|was|are|keeps?|he'?s|she'?s) (beating|hitting|abusing|raping) me\b",
        r"\b(raped|sexually assaulted|molested) me\b",
        r"\bi (was|got|am being|have been) (raped|molested|sexually assaulted)\b",
        r"\bmy life is in danger\b",
    ],
}
_COMPILED = {
    category: [re.compile(p, re.IGNORECASE) for p in patterns]
    for category, patterns in _PATTERNS.items()
}

_EXIT_PHRASES = {
    "done", "i am done", "im done", "stop", "stop now", "please stop",
    "stop the session", "stop session", "stop simulation", "stop the simulation",
    "exit", "exit session", "quit", "end session", "end the session", "finish session",
}


def _normalise(text: str) -> str:
    return text.replace("\u2019", "'").replace("\u2018", "'")


def detect_risk(text: str) -> Optional[str]:
    """Return the matched risk category, or None."""
    text = _normalise(text or "")
    for category, patterns in _COMPILED.items():
        if any(p.search(text) for p in patterns):
            return category
    return None


def scan_conversation(conversation: List[Dict[str, Any]]) -> Optional[str]:
    """Return the first risk category found in the user's messages, or None."""
    for message in conversation or []:
        if message.get("role") == "user":
            category = detect_risk(message.get("content", ""))
            if category:
                return category
    return None


def is_exit_command(text: str) -> bool:
    """True when the whole utterance is a request to leave the session."""
    words = re.sub(r"[^a-z ]", "", _normalise(text or "").lower()).split()
    return " ".join(words) in _EXIT_PHRASES


def safety_message(category: Optional[str] = None) -> str:
    """The message that replaces the therapy reply when risk is detected."""
    opening = (
        "Thank you for telling me this. What you are describing is serious, and "
        "your safety matters more than this session."
    )
    if category == "harm_to_others":
        opening = (
            "Thank you for telling me this. It sounds very intense right now, and "
            "keeping you and others safe matters more than this session."
        )
    return (
        f"{opening} I am an AI and cannot keep you safe, so please contact a real "
        f"person now. {settings.CRISIS_RESOURCES} If you can, move away from "
        "anything you could use to cause harm and stay with someone you trust."
    )
