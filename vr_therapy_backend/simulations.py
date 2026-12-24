"""
Simulation catalogue and rule-based selection (report Table 5.2).

DeepSeek proposes a simulation when it is available. These rules validate its
answer, and choose on their own when the API is down.
"""

import re
from typing import Any, Dict, List, Optional

from config import settings

RELAXATION = "Relaxation and Stress Relief"
EXPOSURE = "Exposure Therapy"
CBT = "Cognitive Behavioral Therapy (CBT)"
MINDFULNESS = "Mindfulness and Focus Training"
SOCIAL = "Social Interaction Simulation"

INTENSITY_LEVELS = ["mild", "moderate", "hard", "extreme"]

CATALOGUE: Dict[str, Dict[str, Any]] = {
    RELAXATION: {
        "code": "VR_RELAXATION_001",
        "scene": "Nature Walk / Breathing",
        "goal": "Relaxation and grounding",
        "keywords": ["anxi", "stress", "overwhelm", "tension", "sleep", "work"],
        "tags": {"anxiety", "anxious", "stress", "apprehensive", "sleep-improvement",
                 "anger", "angry", "anger-management", "workplace-relationships",
                 "annoyed", "furious"},
    },
    EXPOSURE: {
        "code": "VR_EXPOSURE_001",
        "scene": "Controlled Exposure",
        "goal": "Desensitization",
        "keywords": ["phobia", "fear of", "afraid of", "terrified"],
        "tags": {"afraid", "terrified"},
    },
    CBT: {
        "code": "VR_CBT_001",
        "scene": "CBT Logic Puzzle",
        "goal": "Cognitive restructuring",
        "keywords": ["worthless", "self-esteem", "self esteem", "not good enough",
                     "negative self", "failure", "hate myself", "inadequa", "self-doubt",
                     "self doubt", "self-worth", "self worth", "self-critic", "low confidence",
                     "lack of confidence"],
        "tags": {"self_esteem", "ashamed", "embarrassed", "depression", "depressed",
                 "disappointed", "shame", "guilty", "sadness", "sad", "devastated"},
    },
    MINDFULNESS: {
        "code": "VR_MINDFULNESS_001",
        "scene": "Mindfulness Void",
        "goal": "Physiological regulation",
        "keywords": ["panic", "can't breathe", "cannot breathe", "racing", "focus",
                     "concentrat", "overthink"],
        "tags": {"uncertainty"},
    },
    SOCIAL: {
        "code": "VR_SOCIAL_001",
        "scene": "Virtual Cafe Interaction",
        "goal": "Social skills practice",
        "keywords": ["lonely", "loneliness", "isolat", "social anxiety", "no friends"],
        "tags": {"loneliness", "lonely"},
    },
}


def canonical_type(name: Optional[str]) -> Optional[str]:
    """Match a model's wording to a catalogue entry, or None."""
    wanted = (name or "").strip().lower()
    if not wanted:
        return None
    for simulation_type in CATALOGUE:
        full = simulation_type.lower()
        if wanted == full or wanted in full or full in wanted:
            return simulation_type
    return None


def canonical_intensity(value: Optional[str]) -> str:
    value = (value or "").strip().lower()
    return value if value in INTENSITY_LEVELS else "mild"


def is_available(simulation_type: str, platform: Optional[str] = None) -> bool:
    """The headset app has more places than the web version."""
    built = settings.HEADSET_SIMULATIONS if platform == "vr" else settings.AVAILABLE_SIMULATIONS
    return simulation_type in built


def rule_based_selection(
    cause: str, summary: str, tags: List[str], said: str = ""
) -> Dict[str, str]:
    """Pick a simulation from the analysis, the tags and the person's own words."""
    text, said = f"{cause} {summary}".lower(), said.lower()
    best, best_score, evidence = RELAXATION, (0, 0), []
    for simulation_type, entry in CATALOGUE.items():
        hits = [t for t in tags if t in entry["tags"]]
        words = [k for k in entry["keywords"] if k in text]
        own = [k for k in entry["keywords"] if re.search(rf"\b{re.escape(k)}", said)]
        # What is named first matters most when two places fit equally well
        first = min((text.index(k) for k in words), default=len(text))
        score = (len(hits) + 2 * (len(words) + len(own)), -first)
        if (hits or words or own) and score > best_score:
            best, best_score = simulation_type, score
            # Keywords are cut short to match more forms, so show the whole word
            evidence = hits + [
                re.search(rf"[\w'-]*{re.escape(k)}[\w'-]*", f"{text} {said}").group()
                for k in words + own
            ]
    goal = CATALOGUE[best]["goal"].lower()
    if evidence:
        reason = f"Chosen for {goal}, based on: {', '.join(dict.fromkeys(evidence))}."
    else:
        reason = f"No specific pattern stood out, so the gentlest option was chosen, for {goal}."
    # Rules cannot judge severity, so never start above the gentlest level
    return {"simulation_type": best, "intensity": "mild", "reasoning": reason}
