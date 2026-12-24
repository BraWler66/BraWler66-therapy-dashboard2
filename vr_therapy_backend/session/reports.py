"""Builds the final session report for VR and web sessions."""

from datetime import datetime
from typing import Any, Dict

from config import settings


def assess(final_score: float) -> Dict[str, str]:
    """Outcome and recommendation for a 0-100 score."""
    if final_score >= settings.SCORE_EXCELLENT_THRESHOLD:
        return {
            "outcome": "relieved_calm",
            "recommendation": "Session was highly effective. User achieved relief and calmness.",
        }
    if final_score >= settings.SCORE_NORMAL_THRESHOLD:
        return {
            "outcome": "normal",
            "recommendation": "Session was moderately effective. User is in a normal state.",
        }
    return {
        "outcome": "doctor_referral",
        "recommendation": "Session shows limited effectiveness. Professional consultation recommended.",
    }


def session_minutes(session: Dict[str, Any], end_time: str) -> float:
    start = datetime.fromisoformat(session["start_time"])
    return round((datetime.fromisoformat(end_time) - start).total_seconds() / 60, 2)


def build_report(
    session: Dict[str, Any], end_time: str, include_conversation: bool = True
) -> Dict[str, Any]:
    """Every step of a session is optional, so any of these fields may be unset."""
    is_web = session.get("session_type") == "web"
    messages = session.get("conversation") or []
    analysis = session.get("analysis") or {}
    selection = session.get("simulation_selection") or {}
    questionnaire = session.get("post_questionnaire") or {}
    risk = session.get("safety")
    score = questionnaire.get("final_score")

    if is_web:
        assessment = {
            "outcome": "web_session_complete",
            "recommendation": "Web session completed. For a scored assessment, use the VR platform.",
        }
    elif score is None:
        assessment = {
            "outcome": "not_assessed",
            "recommendation": "The questionnaire was not completed, so this session has no score.",
        }
    else:
        assessment = {
            "outcome": questionnaire.get("outcome"),
            "recommendation": questionnaire.get("recommendation"),
        }
    if risk:
        # A good score must never hide a safety concern
        assessment = {
            "outcome": "urgent_referral",
            "recommendation": "High-risk language was detected. Please contact a mental health "
                              f"professional as soon as possible. {settings.CRISIS_RESOURCES}",
        }

    report = {
        "report_id": f"REPORT_{session['session_id']}",
        "session_id": session["session_id"],
        "session_type": session.get("session_type", "vr"),
        "generated_at": datetime.utcnow().isoformat(),
        "user_info": {"user_id": session["user_id"], "user_name": session["user_name"]},
        "session_info": {
            "session_id": session["session_id"],
            "start_time": session["start_time"],
            "end_time": end_time,
            "duration_minutes": session_minutes(session, end_time),
        },
        "conversation": {
            "conversation_id": str(session.get("conversation_id") or session["session_id"]),
            "messages": messages if include_conversation else [],
            "message_count": len(messages),
        },
        "analysis": analysis,
        "simulation": {
            "type": selection.get("simulation_type") or "N/A",
            "intensity": selection.get("intensity") or "N/A",
            "reasoning": selection.get("reasoning") or "N/A",
            "code": session.get("simulation_code") or "N/A",
            "user_accepted": bool(session.get("user_accepted_simulation")),
            "completed": bool(session.get("simulation_completed")),
        },
        "questionnaire": questionnaire,
        "final_assessment": {
            "score": score,
            "improvement_score": None if score is None else round(score / 100, 4),
            **assessment,
        },
        "safety": risk,
    }
    report["summary"] = _summary(report)
    return report


def _summary(report: Dict[str, Any]) -> str:
    analysis = report["analysis"]
    final = report["final_assessment"]
    simulation = report["simulation"]
    score = "Not assessed" if final["score"] is None else f"{final['score']:.1f}/100"
    tags = ", ".join(analysis.get("aggregated_therapy_tags") or []) or "None"
    lines = [
        f"Session summary for {report['user_info']['user_name']}",
        f"Duration: {report['session_info']['duration_minutes']} minutes",
        "",
        f"Underlying concern: {analysis.get('underlying_cause', 'Not analyzed')}",
        f"Conversation: {analysis.get('conversation_summary', 'Not analyzed')}",
        f"Therapy tags: {tags}",
    ]
    if analysis.get("xai_summary"):
        lines += ["", f"Why: {analysis['xai_summary']}"]
    if report["session_type"] != "web":
        status = (
            "completed" if simulation["completed"]
            else "accepted, not finished" if simulation["user_accepted"] else "not taken"
        )
        lines += [
            "",
            f"Simulation: {simulation['type']} ({simulation['intensity']}), {status}",
            f"Reason: {simulation['reasoning']}",
        ]
    lines += ["", f"Score: {score}", f"Recommendation: {final['recommendation']}"]
    return "\n".join(lines)
