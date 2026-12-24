"""Talking to Noor on the website: messages, analysis and report."""

from datetime import datetime
import io
import logging
from typing import Optional, List

from fastapi import HTTPException, UploadFile, File, Form, Query, Depends, status
from fastapi.responses import StreamingResponse

from api.dashboard_schemas import (
    WebSessionCreateRequest, WebSessionCreateResponse, WebMessageRequest, WebMessageResponse,
    WebAudioResponse, WebSessionAnalysisResponse, WebReportGenerateRequest,
    WebReportResponse, SessionListItem
)
from api.router import dashboard_router
from common.auth import get_current_user, ensure_can_access_user
from session import pipeline
from session.pdf_report import generate_pdf_report
from session.reports import build_report
from storage.database import db_manager, ensure_str_keys

logger = logging.getLogger(__name__)


async def _own_web_session(session_id: str, current_user: dict) -> dict:
    """Return a web session after checking that it belongs to this user."""
    session = await pipeline.require_session(session_id)
    if session["user_id"] != current_user["sub"]:
        raise HTTPException(status_code=403, detail="Access denied to this session")
    if session.get("session_type") != "web":
        raise HTTPException(status_code=400, detail="This endpoint is for web sessions only")
    return session


@dashboard_router.post(
    "/sessions/create",
    response_model=WebSessionCreateResponse,
    summary="Create Web Session",
    description="""
    **User creates a new web-based therapy session**
    
    Creates a browser-based chat session (NOT VR). User can then start chatting
    via text or audio messages.
    
    **Session Type:**
    - session_type: 'web' (NOT 'vr')
    - Platform: browser-based dashboard
    - No VR simulation (text/audio chat only)
    """,
    dependencies=[Depends(get_current_user)],
    responses={
        200: {
            "description": "Web session created successfully",
            "content": {
                "application/json": {
                    "example": {
                        "session_id": "SESSION_A3F9C2B1D5E6",
                        "user_id": "USER_A3F9C2B1",
                        "user_name": "John Doe",
                        "session_type": "web",
                        "start_time": "2024-01-15T10:30:00",
                        "message": "Web therapy session created successfully. You can now start chatting."
                    }
                }
            }
        },
        401: {"description": "User authentication required"},
        404: {"description": "User not found"}
    }
)
async def create_web_session(
    request: WebSessionCreateRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    User creates a new web-based therapy session.
    """
    try:
        user_id = current_user["sub"]
        logger.info(f" Creating web session for user: {user_id}")
        
        # Get user details from database
        user = await db_manager.get_user(user_id)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        if not user["is_active"]:
            raise HTTPException(status_code=403, detail="This account has been closed")
        
        # Create web session
        session_data = {
            "user_id": user_id,
            "user_name": user["name"],
            "session_type": request.session_type,
            "metadata": {}
        }
        
        session = await db_manager.create_session(session_data)
        
        logger.info(f" Web session created: {session['session_id']}")
        
        return WebSessionCreateResponse(
            session_id=session["session_id"],
            user_id=user_id,
            user_name=user["name"],
            session_type=request.session_type,
            start_time=session["start_time"],
            message="Web therapy session created successfully. You can now start chatting."
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f" Session creation failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@dashboard_router.get(
    "/sessions/my-sessions",
    response_model=List[SessionListItem],
    summary="Get My Sessions",
    description="""
    **User retrieves their own session history**
    
    Returns list of user's web sessions, sorted by most recent first.
    """,
    dependencies=[Depends(get_current_user)],
    responses={
        200: {
            "description": "List of user's web sessions",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "session_id": "SESSION_A3F9C2B1D5E6",
                            "user_id": "USER_A3F9C2B1",
                            "user_name": "John Doe",
                            "session_type": "web",
                            "start_time": "2024-01-15T10:30:00",
                            "end_time": "2024-01-15T11:00:00",
                            "status": "completed",
                            "message_count": 12,
                            "has_report": True
                        }
                    ]
                }
            }
        },
        401: {"description": "User authentication required"}
    }
)
async def get_my_sessions(
    limit: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """
    User retrieves their own session history, web and VR.
    """
    try:
        user_id = current_user["sub"]
        logger.info(f" Fetching sessions for user: {user_id}")
        
        # Both web and VR sessions, told apart by session_type
        sessions = await db_manager.get_user_sessions(
            user_id=user_id,
            limit=limit
        )
        
        # Convert to response model
        session_list = []
        for session in sessions:
            session_list.append(SessionListItem(
                session_id=session["session_id"],
                user_id=session["user_id"],
                user_name=session["user_name"],
                session_type=session.get("session_type", "web"),
                start_time=session["start_time"],
                end_time=session.get("end_time"),
                status=session.get("status", "active"),
                message_count=len(session.get("conversation", [])),
                has_report=session.get("has_report", False)
            ))
        
        logger.info(f"Fetched {len(session_list)} sessions")
        return session_list
        
    except Exception as e:
        logger.error(f" Failed to fetch sessions: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@dashboard_router.post(
    "/chat/message",
    response_model=WebMessageResponse,
    summary="Send Text Message",
    description="""
    **User sends text message and receives therapy response**
    
    Complete text-based chat flow: User message → Mistral → DeepSeek → Response.
    
    **Flow:**
    1. User sends text message
    2. Validates session (must be 'web' type)
    3. Validates conversation integrity
    4. Generates response with Mistral
    5. Refines response with DeepSeek
    6. Saves both messages to database
    7. Returns refined response
    
    **Conversation Safety:**
    - Validates user/assistant alternation
    - Fixes orphaned messages before processing
    - Atomic DB writes (both messages or none)
    """,
    dependencies=[Depends(get_current_user)],
    responses={
        200: {
            "description": "Message processed, response returned",
            "content": {
                "application/json": {
                    "example": {
                        "session_id": "SESSION_A3F9C2B1D5E6",
                        "user_message": "I've been feeling anxious lately",
                        "bot_response": "I understand that anxiety can be overwhelming...",
                        "timestamp": "2024-01-15T10:30:00",
                        "conversation_count": 4
                    }
                }
            }
        },
        400: {"description": "Invalid session or conversation corrupted"},
        401: {"description": "User authentication required"},
        403: {"description": "Access denied to this session"},
        404: {"description": "Session not found"}
    }
)
async def send_text_message(
    request: WebMessageRequest,
    current_user: dict = Depends(get_current_user)
):
    """Reply to a text message in a web session"""
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    with pipeline.exclusive_turn(request.session_id):
        session = await _own_web_session(request.session_id, current_user)
        result = await pipeline.process_message(session, request.message)
    return WebMessageResponse(
        session_id=request.session_id,
        user_message=request.message,
        bot_response=result["response"],
        timestamp=datetime.utcnow().isoformat(),
        conversation_count=result["conversation_count"],
        crisis=result["crisis"],
        safe_mode=result["safe_mode"]
    )


@dashboard_router.post(
    "/chat/audio",
    response_model=WebAudioResponse,
    summary="Send Audio Message",
    description="""
    **User sends audio message, gets transcribed and receives therapy response**
    
    Complete audio flow: Audio → Whisper → Mistral → DeepSeek → Text Response.
    
    **Flow:**
    1. User uploads audio file (mp3, wav, etc.)
    2. Whisper transcribes audio to text
    3. Validates session (must be 'web' type)
    4. Saves transcription as user message
    5. Generates response with Mistral
    6. Refines response with DeepSeek
    7. Saves assistant response
    8. Returns transcription and response (TEXT ONLY, no TTS)
    
    **Note:** This endpoint returns TEXT response, not audio.
    For audio response, use separate TTS endpoint.
    """,
    dependencies=[Depends(get_current_user)],
    responses={
        200: {
            "description": "Audio transcribed and processed",
            "content": {
                "application/json": {
                    "example": {
                        "session_id": "SESSION_A3F9C2B1D5E6",
                        "transcription": "I've been feeling anxious lately",
                        "bot_response": "I understand that anxiety can be overwhelming...",
                        "timestamp": "2024-01-15T10:30:00",
                        "conversation_count": 4
                    }
                }
            }
        },
        400: {"description": "Invalid session or audio file"},
        401: {"description": "User authentication required"},
        403: {"description": "Access denied to this session"},
        404: {"description": "Session not found"}
    }
)
async def send_audio_message(
    session_id_form: Optional[str] = Form(None, alias="session_id"),
    session_id_query: Optional[str] = Query(None, alias="session_id"),
    audio: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Transcribe a voice message in a web session and reply with text"""
    session_id = session_id_form or session_id_query
    if not session_id:
        raise HTTPException(status_code=422, detail="session_id is required")
    with pipeline.exclusive_turn(session_id):
        session = await _own_web_session(session_id, current_user)
        transcription = await pipeline.transcribe_upload(audio)
        if not transcription:
            raise HTTPException(status_code=400, detail="No speech was heard. Please try again.")
        result = await pipeline.process_message(session, transcription)
    return WebAudioResponse(
        session_id=session_id,
        transcription=transcription,
        bot_response=result["response"],
        timestamp=datetime.utcnow().isoformat(),
        conversation_count=result["conversation_count"],
        crisis=result["crisis"],
        safe_mode=result["safe_mode"]
    )


@dashboard_router.post(
    "/sessions/{session_id}/analyze",
    response_model=WebSessionAnalysisResponse,
    summary="Analyze Web Session",
    description="""
    **Analyze web session to extract insights**
    
    Uses BERT for tagging and T5 for analysis to extract:
    - Underlying cause of user's concerns
    - Conversation summary
    - Aggregated therapy tags
    
    **Flow:**
    1. Tags user messages with BERT (emotion, topic, severity)
    2. Analyzes conversation with T5
    3. Extracts underlying cause and summary
    4. Aggregates therapy tags
    5. Saves analysis to session
    
    **NO VR SIMULATION** - Web sessions don't include VR.
    After analysis, user can generate report directly.
    """,
    dependencies=[Depends(get_current_user)],
    responses={
        200: {
            "description": "Session analyzed successfully",
            "content": {
                "application/json": {
                    "example": {
                        "session_id": "SESSION_A3F9C2B1D5E6",
                        "underlying_cause": "Work-related stress and anxiety",
                        "conversation_summary": "User discussed feelings of overwhelm...",
                        "aggregated_therapy_tags": ["anxiety", "stress", "work_pressure"],
                        "analysis_timestamp": "2024-01-15T10:30:00",
                        "ready_for_download": True,
                        "message": "Session analyzed successfully. You can now download your report."
                    }
                }
            }
        },
        400: {"description": "No conversation found or invalid session type"},
        401: {"description": "User authentication required"},
        403: {"description": "Access denied to this session"},
        404: {"description": "Session not found"}
    }
)
async def analyze_web_session(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Tag and analyze a web session"""
    session = await _own_web_session(session_id, current_user)
    if not session.get("conversation"):
        raise HTTPException(status_code=400, detail="No conversation found in session")
    await pipeline.tag_session(session)
    analysis = await pipeline.analyze_session(session, {"status": "analyzed"})
    return WebSessionAnalysisResponse(
        session_id=session_id,
        underlying_cause=analysis["underlying_cause"],
        conversation_summary=analysis["conversation_summary"],
        aggregated_therapy_tags=analysis["aggregated_therapy_tags"],
        analysis_timestamp=analysis["timestamp"],
        ready_for_download=True,
        message="Session analyzed successfully. You can now download your report."
    )


@dashboard_router.post(
    "/sessions/{session_id}/report",
    response_model=WebReportResponse,
    summary="Generate Web Report",
    description="""
    **Generate simplified report for web session**
    
    Creates a comprehensive therapy report including:
    - Session information (duration, message count)
    - Conversation summary
    - Underlying cause analysis
    - Therapy tags
    - NO VR simulation data (web sessions don't have VR)
    - NO post-questionnaire (web sessions don't use CNN scoring)
    """,
    dependencies=[Depends(get_current_user)],
    responses={
        200: {
            "description": "Report generated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "report_id": "REPORT_A3F9C2B1D5E6",
                        "session_id": "SESSION_A3F9C2B1D5E6",
                        "user_id": "USER_A3F9C2B1",
                        "user_name": "John Doe",
                        "generated_at": "2024-01-15T10:30:00",
                        "conversation_summary": "User discussed work stress...",
                        "underlying_cause": "Work-related anxiety",
                        "therapy_tags": ["anxiety", "stress"],
                        "message_count": 12,
                        "session_duration_minutes": 25.5,
                        "report_url": "/api/v1/dashboard/reports/SESSION_A3F9C2B1D5E6/download"
                    }
                }
            }
        },
        400: {"description": "Analysis must be completed first"},
        401: {"description": "User authentication required"},
        403: {"description": "Access denied to this session"},
        404: {"description": "Session not found"}
    }
)
async def generate_web_report(
    session_id: str,
    request: WebReportGenerateRequest,
    current_user: dict = Depends(get_current_user)
):
    """Build and store the report for a web session"""
    session = await _own_web_session(session_id, current_user)
    analysis = session.get("analysis")
    if not analysis:
        raise HTTPException(
            status_code=400, detail="Session must be analyzed before generating report"
        )
    end_time = datetime.utcnow().isoformat()
    report = ensure_str_keys(build_report(session, end_time, request.include_conversation))
    await db_manager.save_final_report(session_id, report)
    await db_manager.update_session(session_id, {
        "has_report": True,
        "status": "completed",
        "end_time": end_time
    })
    return WebReportResponse(
        report_id=report["report_id"],
        session_id=session_id,
        user_id=session["user_id"],
        user_name=session["user_name"],
        generated_at=report["generated_at"],
        conversation_summary=analysis["conversation_summary"],
        underlying_cause=analysis["underlying_cause"],
        therapy_tags=analysis["aggregated_therapy_tags"],
        message_count=report["conversation"]["message_count"],
        session_duration_minutes=report["session_info"]["duration_minutes"],
        report_url=f"/dashboard/api/v1/dashboard/reports/{session_id}/download"
    )


@dashboard_router.get(
    "/reports/{session_id}/download",
    summary="Download Web Report",
    description="Download report as PDF",
    dependencies=[Depends(get_current_user)],
    responses={
        200: {"description": "PDF file stream", "content": {"application/pdf": {}}},
        400: {"description": "Invalid session type (not web)"},
        401: {"description": "User authentication required"},
        403: {"description": "Access denied to this session"},
        404: {"description": "Session or report not found"}
    }
)
async def download_web_report(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Download one of your own reports as PDF"""
    session = await pipeline.require_session(session_id)
    ensure_can_access_user(current_user, session["user_id"])
    report = await db_manager.get_final_report(session_id)
    if not report:
        raise HTTPException(
            status_code=404, detail="Report not found. Please generate the report first."
        )
    pdf_data = await generate_pdf_report(report)
    await db_manager.track_report_download(
        user_id=session["user_id"],
        session_id=session_id,
        report_id=report["report_id"],
        download_type="pdf"
    )
    return StreamingResponse(
        io.BytesIO(pdf_data),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=therapy_report_{session_id}.pdf"
        }
    )
