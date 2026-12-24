"""
Lumora - FastAPI Backend

Runs in Safe Mode when a model or external API is missing: the affected step
falls back and /health reports "degraded" instead of the server failing to start.
"""

import asyncio
import csv
import io
import json
import logging
import re
import sys
import time
import unicodedata
from collections import OrderedDict, defaultdict, deque
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Dict, Optional
from urllib.parse import quote

import psutil
from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response, StreamingResponse
from sqlalchemy.exc import SQLAlchemyError

from session import pipeline
from session import safety
from session import simulations
from session import model_trace as trace
from common.auth import (
    AuthenticationError, create_vr_token, decode_access_token, ensure_can_access_user,
    get_current_admin, get_optional_token, require_token
)
from config import (
    POST_QUESTIONNAIRE_CHOICES, POST_QUESTIONNAIRE_QUESTIONS, choice_score, settings,
    validate_settings,
)
from api import dashboard_router
from storage.database import db_manager, ensure_str_keys
from api.game_schemas import (
    FinalReportResponse, PostQuestionnaireRequest, SessionCreateResponse, UserLoginRequest
)
from session.reports import assess, build_report
from session.simulation_codes import simulation_service
from ai import (
    ServiceUnavailable, emotion_service, cnn_scoring_service, deepseek_service,
    elevenlabs_service, mistral_service, t5_analyzer_service,
    whisper_service
)
from common.logs import log_stream_manager, setup_logging
from session.pdf_report import generate_pdf_report

# Windows consoles default to a code page that cannot print every log message
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")

setup_logging()
logger = logging.getLogger(__name__)


# ========================= STARTUP & SHUTDOWN =========================

def database_ready() -> bool:
    return db_manager.is_connected


async def _connect_database(retry_seconds: int = 30):
    """Keep trying, so a database outage at startup heals without a restart."""
    while not database_ready():
        await asyncio.sleep(retry_seconds)
        try:
            await db_manager.connect()
        except Exception as e:
            logger.error(f"Database still unavailable: {type(e).__name__}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Lumora Backend...")
    errors, warnings = validate_settings()
    for message in errors:
        logger.error(message)
    for message in warnings:
        logger.warning(message)

    reconnect = None
    try:
        await db_manager.connect()
    except Exception:
        reconnect = asyncio.create_task(_connect_database())

    # Hearing and speaking come first: they are small, and a visit cannot work without them
    for service in (whisper_service, elevenlabs_service, deepseek_service):
        await service.initialize()
    for name, service in (
        ("Mistral", mistral_service),
        ("Emotion reader", emotion_service),
        ("T5 analyzer", t5_analyzer_service),
        ("CNN scorer", cnn_scoring_service),
    ):
        try:
            await service.load_model()
        except Exception as e:
            logger.error(f"{name} is unavailable, continuing in Safe Mode: {e}")
    logger.info("API is ready to accept requests")

    yield

    logger.info("Shutting down...")
    if reconnect:
        reconnect.cancel()
    await db_manager.disconnect()
    for service in (
        mistral_service, emotion_service, t5_analyzer_service, cnn_scoring_service
    ):
        await service.cleanup()


app = FastAPI(
    title=f"{settings.APP_NAME} API",
    description="Backend for VR and web therapy sessions with AI analysis",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)


# ========================= MIDDLEWARE & ERRORS =========================

_requests = defaultdict(deque)
_LOGIN_PATHS = ("/login", "/verify-code", "/enter")


def _client(request: Request) -> str:
    """Who is calling. The website passes visitors on from this computer and names them."""
    host = request.client.host if request.client else "unknown"
    if host in ("127.0.0.1", "::1"):
        # The last address was added by our own website; earlier ones could be made up
        for address in reversed(request.headers.get("x-forwarded-for", "").split(",")):
            address = address.strip().removeprefix("::ffff:")
            if address and address not in ("127.0.0.1", "::1"):
                return address
    return host


@app.middleware("http")
async def guard(request: Request, call_next):
    """Per-client rate limit, and a clear error while the database is down."""
    path = request.url.path
    is_api = path.startswith(("/api/", "/dashboard/"))
    if is_api and request.method != "OPTIONS":
        if settings.RATE_LIMIT_ENABLED:
            is_login = path.endswith(_LOGIN_PATHS)
            limit = (
                settings.LOGIN_RATE_LIMIT_PER_MINUTE if is_login
                else settings.RATE_LIMIT_PER_MINUTE
            )
            client = _client(request)
            now = time.monotonic()
            if len(_requests) > 10000:
                _requests.clear()
            recent = _requests[(client, is_login)]
            while recent and now - recent[0] > 60:
                recent.popleft()
            if len(recent) >= limit:
                return JSONResponse(
                    {"detail": "Too many requests. Please wait a minute."}, status_code=429,
                    headers={"Retry-After": "60"},
                )
            recent.append(now)
        if not database_ready():
            return JSONResponse({"detail": "Database unavailable"}, status_code=503)
    return await call_next(request)


# Added after the guard so that its error responses carry CORS headers too
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_CREDENTIALS and "*" not in settings.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Transcription", "X-Response-Text", "X-Session-ID", "X-Crisis"],
)


@app.exception_handler(ServiceUnavailable)
async def service_unavailable(request: Request, exc: ServiceUnavailable):
    logger.error(f"{request.url.path}: {exc}")
    return JSONResponse({"detail": str(exc)}, status_code=503)


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, exc: SQLAlchemyError):
    logger.error(f"{request.url.path}: database error {type(exc).__name__}: {exc}")
    return JSONResponse({"detail": "Database unavailable"}, status_code=503)


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    # Details go to the log, never to the client
    logger.error(f"{request.url.path}: unexpected error", exc_info=exc)
    return JSONResponse({"detail": "Internal server error"}, status_code=500)


app.include_router(dashboard_router, prefix="/dashboard", tags=["Dashboard"])


# ========================= REQUEST HELPERS =========================

async def request_values(request: Request) -> Dict[str, Any]:
    """Merge query, form and JSON values: the Unity app and scripts differ in style."""
    values: Dict[str, Any] = {}
    content_type = request.headers.get("content-type", "")
    if content_type.startswith("application/json"):
        try:
            body = await request.json()
        except ValueError:
            body = None
        if isinstance(body, dict):
            values.update(body)
    elif content_type.startswith(("multipart/form-data", "application/x-www-form-urlencoded")):
        values.update({k: v for k, v in (await request.form()).items() if isinstance(v, str)})
    values.update(request.query_params)
    return values


async def vr_session_id(
    values: Dict[str, Any] = Depends(request_values),
    token: Optional[Dict[str, Any]] = Depends(get_optional_token),
) -> str:
    """The session this call is about, after checking the caller may use it."""
    session_id = str(values.get("session_id") or "").strip()
    if not session_id:
        raise HTTPException(status_code=422, detail="session_id is required")
    if token is None and settings.VR_AUTH_REQUIRED:
        raise HTTPException(status_code=401, detail="Authentication required")
    session = await pipeline.require_session(session_id)
    if token is not None:
        ensure_can_access_user(token, session["user_id"])
    return session_id


def required_text(values: Dict[str, Any], *names: str, limit: int) -> str:
    text = next((str(values[n]).strip() for n in names if values.get(n)), "")
    if not text:
        raise HTTPException(status_code=400, detail=f"{names[0]} cannot be empty")
    if len(text) > limit:
        raise HTTPException(status_code=413, detail=f"{names[0]} too long (max {limit} characters)")
    return text


def header_safe(text: str) -> str:
    """HTTP headers only carry one line of plain ASCII."""
    text = text.replace("\u2019", "'").replace("\u2018", "'")
    text = text.replace("\u201c", '"').replace("\u201d", '"').replace("\u2014", "-").replace("\u2013", "-")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", text).strip()[:4000]


# ========================= HEALTH & MONITORING =========================

@app.get("/health")
async def health_check():
    """Status of every service. "degraded" means at least one step uses a fallback."""
    models = {
        "mistral": mistral_service.is_loaded,
        "emotion": emotion_service.is_loaded,
        "t5": t5_analyzer_service.is_loaded,
        "cnn": cnn_scoring_service.is_loaded,
    }
    database = database_ready() and await db_manager.check_connection()
    services = {
        "database": database,
        "mistral": models["mistral"],
        "emotion_reader": models["emotion"],
        "t5_analyzer": models["t5"],
        "cnn_scoring": models["cnn"],
        "deepseek_api": await deepseek_service.check_health(),
        "elevenlabs_api": await elevenlabs_service.check_health(),
        "whisper_api": await whisper_service.check_health(),
    }
    body = {
        "status": "unhealthy" if not database else "healthy" if all(services.values()) else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "services": services,
        "models_loaded": models,
    }
    return JSONResponse(body, status_code=200 if database else 503)


@app.get("/health/detailed", dependencies=[Depends(get_current_admin)])
async def detailed_health_check():
    return {
        "system": {
            "cpu_percent": await asyncio.to_thread(psutil.cpu_percent, 1),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_percent": psutil.disk_usage(".").percent,
            "process_memory_mb": psutil.Process().memory_info().rss / 1024 / 1024,
        },
        "database": await db_manager.get_stats() if database_ready() else {"connected": False},
        "models": {
            "mistral": mistral_service.get_stats(),
            "emotion": emotion_service.get_stats(),
            "t5": t5_analyzer_service.get_stats(),
            "cnn": cnn_scoring_service.get_stats(),
        },
        "api_services": {
            "deepseek": await deepseek_service.get_stats(),
            "elevenlabs": await elevenlabs_service.get_stats(),
            "whisper": await whisper_service.get_stats(),
        },
    }


@app.websocket("/ws/logs")
async def websocket_logs(websocket: WebSocket):
    """Live logs for admins. The first message must be {"token": "<admin token>"}."""
    await websocket.accept()
    try:
        first = await asyncio.wait_for(websocket.receive_json(), timeout=10)
        if decode_access_token(str(first["token"])).get("role") != "admin":
            raise AuthenticationError("Admin access required")
    except WebSocketDisconnect:
        return
    except Exception:
        await websocket.close(code=1008, reason="Admin token required")
        return

    queue = log_stream_manager.subscribe()
    try:
        while True:
            await websocket.send_json(await queue.get())
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        log_stream_manager.unsubscribe(queue)


@app.get("/logs/stream", dependencies=[Depends(get_current_admin)])
async def stream_logs():
    """Live logs for admins as server-sent events"""
    async def log_generator():
        queue = log_stream_manager.subscribe()
        try:
            while True:
                try:
                    entry = await asyncio.wait_for(queue.get(), timeout=15)
                    yield f"data: {json.dumps(entry)}\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            log_stream_manager.unsubscribe(queue)

    return StreamingResponse(log_generator(), media_type="text/event-stream")


@app.get("/logs/recent", dependencies=[Depends(get_current_admin)])
async def get_recent_logs(limit: int = 100, level: Optional[str] = None):
    logs = await log_stream_manager.get_recent_logs(limit=limit, level=level)
    return {"logs": logs, "count": len(logs)}


# ========================= USER & SESSION MANAGEMENT (VR) =========================

@app.post("/api/v1/user/login", response_model=SessionCreateResponse)
async def user_login(request: UserLoginRequest):
    """Log a VR user in, registering a new ID on first use, and start a session."""
    try:
        user = await db_manager.verify_vr_user(request.name, request.user_id)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    if not user:
        if not settings.VR_AUTO_REGISTER:
            raise HTTPException(status_code=404, detail="User not found. Please register first.")
        user = await db_manager.create_vr_user(request.name, request.user_id)

    session = await db_manager.create_session({
        "user_id": user["user_id"],
        "user_name": user["name"],
        "session_type": "vr",
        "metadata": {"platform": "vr", "login_method": "vr_headset"},
    })
    logger.info(f"VR session created: {session['session_id']}")
    return SessionCreateResponse(
        session_id=session["session_id"],
        user_id=user["user_id"],
        user_name=user["name"],
        message="Session started successfully",
        start_time=session["start_time"],
        access_token=create_vr_token(user["user_id"], user["name"]),
    )


@app.get("/api/v1/user/{user_id}/sessions")
async def get_user_sessions(user_id: str, limit: int = 10, token: dict = Depends(require_token)):
    ensure_can_access_user(token, user_id)
    sessions = await db_manager.get_user_sessions(user_id, limit=limit, session_type="vr")
    return {"user_id": user_id, "sessions": sessions, "count": len(sessions)}


@app.get("/api/v1/user/{user_id}/progress")
async def get_user_progress(user_id: str, token: dict = Depends(require_token)):
    """Improvement score history across a user's sessions"""
    ensure_can_access_user(token, user_id)
    sessions = await db_manager.get_user_sessions(user_id, limit=1000)
    return pipeline.build_progress(user_id, sessions)


@app.get("/api/v1/session/{session_id}")
async def get_session_details(session_id: str, token: dict = Depends(require_token)):
    session = await pipeline.require_session(session_id)
    ensure_can_access_user(token, session["user_id"])
    return session


# ========================= CONVERSATION & THERAPY FLOW =========================

# Greetings, questions and exercise lines are the same in every session. Kept in
# memory only, and marked in the measurements, since no model runs for them again.
_spoken: "OrderedDict[str, bytes]" = OrderedDict()
SPOKEN_KEPT = 80
_voice_turn = asyncio.Lock()


async def speak(text: str) -> bytes:
    if text in _spoken:
        _spoken.move_to_end(text)
        await trace.note("voice", trace.KEPT, 0, f"{len(_spoken[text]) // 1024} KB of speech")
        return _spoken[text]
    # One line at a time, so that a measured time is the voice's own and not the queue's
    async with _voice_turn:
        if text in _spoken:  # made while this one waited
            return _spoken[text]
        audio = await trace.run(
            "voice", trace.CLOUD if settings.ELEVENLABS_API_KEY else trace.LOCAL,
            elevenlabs_service.text_to_speech(text),
            lambda audio: (f"{len(audio) // 1024} KB of speech", None),
        )
    _spoken[text] = audio
    while len(_spoken) > SPOKEN_KEPT:
        _spoken.popitem(last=False)
    return audio


async def _ended(session_id: str, transcription: str) -> Dict[str, Any]:
    await db_manager.end_session(session_id)
    return {
        "session_id": session_id,
        "transcription": transcription,
        "session_ended": True,
        "message": "Session ended by user",
        "timestamp": datetime.utcnow().isoformat(),
    }


@app.post("/api/v1/conversation/transcribe")
async def transcribe_audio(
    session_id: str = Depends(vr_session_id), audio: UploadFile = File(...)
):
    """Transcribe speech and store it as a user message. Follow with /respond."""
    with pipeline.exclusive_turn(session_id):
        await pipeline.require_active_vr_session(session_id)
        text = await pipeline.transcribe_upload(audio)
        if safety.is_exit_command(text):
            return await _ended(session_id, text)
        if text:
            category = safety.detect_risk(text)
            if category:
                await db_manager.flag_session_risk(session_id, category)
            await db_manager.add_conversation_message(
                session_id, role="user", content=pipeline.redact_pii(text)
            )
    return {
        "session_id": session_id,
        "transcription": text,
        "session_ended": False,
        "timestamp": datetime.utcnow().isoformat(),
    }


@app.post("/api/v1/conversation/respond")
async def generate_therapy_response(
    session_id: str = Depends(vr_session_id), values: dict = Depends(request_values)
):
    """Reply to a text message"""
    text = required_text(values, "user_message", limit=5000)
    with pipeline.exclusive_turn(session_id):
        session = await pipeline.require_active_vr_session(session_id)
        if safety.is_exit_command(text):
            return {**await _ended(session_id, text), "response": ""}
        result = await pipeline.process_message(session, text)
    return {
        "session_id": session_id,
        "session_ended": False,
        "timestamp": datetime.utcnow().isoformat(),
        **result,
    }


@app.post("/api/v1/conversation/speak")
async def convert_text_to_speech(
    session_id: str = Depends(vr_session_id), values: dict = Depends(request_values)
):
    """Convert assistant text into speech"""
    text = required_text(values, "text", limit=5000)
    audio = await speak(text)
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


@app.post("/api/v1/conversation/complete")
async def complete_conversation_flow(
    session_id: str = Depends(vr_session_id), audio: UploadFile = File(...)
):
    """Speech in, speech out. Returns JSON instead when no audio can be produced."""
    with pipeline.exclusive_turn(session_id):
        session = await pipeline.require_active_vr_session(session_id)
        text = await pipeline.transcribe_upload(audio)
        if not text:
            raise HTTPException(status_code=400, detail="No speech was heard. Please try again.")
        if safety.is_exit_command(text):
            return await _ended(session_id, text)
        result = await pipeline.process_message(session, text)

    try:
        speech = await speak(result["response"])
    except Exception as e:
        logger.warning(f"Speech unavailable, returning text only: {e}")
        return {
            "session_id": session_id,
            "transcription": text,
            "session_ended": False,
            "audio_available": False,
            "timestamp": datetime.utcnow().isoformat(),
            **result,
        }
    return Response(speech, media_type="audio/mpeg", headers={
        "X-Transcription": header_safe(text),
        "X-Response-Text": header_safe(result["response"]),
        "X-Session-ID": quote(session_id),
        "X-Crisis": str(result["crisis"]).lower(),
        "Cache-Control": "no-store",
    })


# ========================= ANALYSIS & TAGGING =========================

@app.post("/api/v1/analysis/tag-conversation")
async def tag_conversation(session_id: str = Depends(vr_session_id)):
    """Tag every user message with BERT"""
    tagged = await pipeline.tag_session(await pipeline.require_session(session_id))
    return {
        "session_id": session_id,
        "tagged_messages": len(tagged),
        "tagged_conversation": tagged,
    }


@app.post("/api/v1/analysis/analyze")
async def analyze_conversation(session_id: str = Depends(vr_session_id)):
    """Find the underlying cause, summarise, and explain the result"""
    analysis = await pipeline.analyze_session(await pipeline.require_session(session_id))
    return {"session_id": session_id, "analysis": analysis}


@app.get("/api/v1/analysis/models")
async def models_at_work(session_id: str = Depends(vr_session_id)):
    """What each model did in this session, how long it took and where it ran"""
    return {"session_id": session_id, "models": await trace.summary(session_id)}


@app.get("/api/v1/research/model-runs.csv", dependencies=[Depends(get_current_admin)])
async def export_model_runs():
    """Every model run for analysis. Sessions are numbered, never named."""
    numbers: Dict[str, int] = {}
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["session", "step", "engine", "milliseconds", "result", "confidence", "ok"])
    for run in await db_manager.get_model_runs():
        number = numbers.setdefault(run["session_id"], len(numbers) + 1)
        writer.writerow([number] + [
            run[k] for k in ("step", "engine", "milliseconds", "result", "confidence", "ok")
        ])
    return Response(out.getvalue(), media_type="text/csv", headers={
        "Content-Disposition": 'attachment; filename="model-runs.csv"'
    })


# ========================= SIMULATION SELECTION =========================

@app.post("/api/v1/simulation/select")
async def select_simulation(session_id: str = Depends(vr_session_id)):
    """Recommend a simulation, offering an existing one when it is not built yet"""
    session = await pipeline.require_session(session_id)
    if session.get("safety"):
        # Emergency escalation overrides the therapy flow (UC-08)
        message = safety.safety_message(session["safety"].get("category"))
        return {
            "session_id": session_id, "simulation_available": False, "crisis": True,
            "simulation_code": "", "simulation_name": "", "reason": message, "message": message,
        }
    analysis = session.get("analysis")
    if not analysis:
        raise HTTPException(
            status_code=400, detail="Analysis must be completed before simulation selection"
        )

    started = time.perf_counter()
    selection = await deepseek_service.select_simulation(
        underlying_cause=analysis["underlying_cause"],
        conversation_summary=analysis["conversation_summary"],
        therapy_tags=analysis["aggregated_therapy_tags"],
        said=" ".join(
            m["content"] for m in session.get("conversation") or [] if m["role"] == "user"
        ),
    )
    await trace.note(
        "choice", trace.RULES if selection.get("selected_by") == "rules" else trace.CLOUD,
        time.perf_counter() - started, selection["simulation_type"],
    )
    wanted = selection["simulation_type"]
    available = simulations.is_available(wanted, (session.get("metadata") or {}).get("platform"))
    if not available:
        logger.warning(f"Simulation not built yet: {wanted}")
    offered = wanted if available else simulations.RELAXATION
    code = await simulation_service.get_simulation_code(offered)
    await db_manager.update_session(session_id, {
        "simulation_selection": selection,
        "simulation_available": available,
        "offered_simulation": offered,
    })

    message = "Simulation ready. Say 'OK' to start the VR experience."
    if not available:
        message = (
            f"{wanted} would suit you best, but it is not available yet. Would you like "
            f"'{offered}' instead? Say 'OK' to continue or 'No' to go to your report."
        )
    return {
        "session_id": session_id,
        "simulation_available": available,
        "crisis": False,
        "simulation_type": wanted,
        "requested_simulation": wanted,
        "available_simulation": offered,
        "intensity": selection["intensity"],
        "simulation_code": code,
        "simulation_name": offered,
        "reason": selection["reasoning"],
        "message": message,
    }


@app.post("/api/v1/simulation/confirm")
async def confirm_simulation(
    session_id: str = Depends(vr_session_id), values: dict = Depends(request_values)
):
    """Record the user's OK or No"""
    raw = required_text(values, "user_decision", "decision", limit=50)
    decision = re.sub(r"[^a-z]", "", raw.lower())
    session = await pipeline.require_session(session_id)

    if decision in ("no", "nothanks", "nope"):
        await db_manager.update_session(session_id, {"user_accepted_simulation": False})
        return {
            "session_id": session_id,
            "accepted": False,
            "message": "Simulation declined. Proceeding to final report generation.",
        }
    if decision not in ("ok", "okay", "yes", "yeah", "sure"):
        raise HTTPException(
            status_code=400, detail="Invalid decision. Please respond with 'OK' or 'No'"
        )
    if session.get("safety"):
        raise HTTPException(
            status_code=409, detail=safety.safety_message(session["safety"].get("category"))
        )
    if not session.get("simulation_selection"):
        raise HTTPException(status_code=400, detail="No simulation has been selected yet")

    code = await simulation_service.get_simulation_code(
        session.get("offered_simulation") or simulations.RELAXATION
    )
    await db_manager.update_session(session_id, {
        "user_accepted_simulation": True,
        "simulation_code": code,
    })
    return {
        "session_id": session_id,
        "accepted": True,
        "simulation_code": code,
        "intensity": session["simulation_selection"].get("intensity", "mild"),
        "duration_minutes": settings.SIMULATION_DURATION_MINUTES,
        "message": "Starting the VR simulation. Say 'Stop' at any time to leave.",
    }


@app.post("/api/v1/simulation/complete")
async def simulation_completed(session_id: str = Depends(vr_session_id)):
    session = await pipeline.require_session(session_id)
    if not session.get("user_accepted_simulation"):
        raise HTTPException(status_code=400, detail="No simulation was started in this session")
    await db_manager.update_session(session_id, {
        "simulation_completed": True,
        "simulation_end_time": datetime.utcnow().isoformat(),
    })
    return {
        "session_id": session_id,
        "message": "Simulation completed. Ready for post-questionnaire.",
        "next_step": "post_questionnaire",
    }


# ========================= POST-QUESTIONNAIRE & SCORING =========================

@app.get("/api/v1/questionnaire")
async def get_questionnaire():
    """The six questions with the answers that can be picked"""
    return [
        {"question": question, "choices": choices}
        for question, choices in zip(POST_QUESTIONNAIRE_QUESTIONS, POST_QUESTIONNAIRE_CHOICES)
    ]


@app.post("/api/v1/questionnaire/submit")
async def submit_questionnaire(
    answers: PostQuestionnaireRequest, session_id: str = Depends(vr_session_id)
):
    """Store the six answers, then score them"""
    for answer in answers.answers:
        category = safety.detect_risk(answer)
        if category:
            await db_manager.flag_session_risk(session_id, category)
    stored = [pipeline.redact_pii(answer) for answer in answers.answers]
    # Saved first, so feedback survives a scoring failure (TC-09)
    await db_manager.update_session(session_id, {
        "post_questionnaire": {
            "answers": stored, "final_score": None, "timestamp": datetime.utcnow().isoformat()
        }
    })

    started, free_text = time.perf_counter(), 0
    scores = []
    for i, answer in enumerate(stored, 1):
        score = choice_score(i, answer)
        if score is None:
            score = await cnn_scoring_service.score_answer(i, answer)
            free_text += 1
        scores.append(score)
    final_score = float(await cnn_scoring_service.calculate_final_score(scores))
    await trace.note(
        "score", trace.LOCAL if free_text else trace.RULES, time.perf_counter() - started,
        f"{final_score:.0f} of 100",
    )
    result = {
        "question_scores": [
            {"question": str(i), "answer": answer, "score": score}
            for i, (answer, score) in enumerate(zip(stored, scores), 1)
        ],
        "weights_applied": ensure_str_keys(cnn_scoring_service.question_weights),
        "final_score": final_score,
        "improvement_score": round(final_score / 100, 4),
        **assess(final_score),
        "timestamp": datetime.utcnow().isoformat(),
    }
    await db_manager.update_session(session_id, {"post_questionnaire": result})
    return {
        "session_id": session_id,
        "final_score": final_score,
        "improvement_score": result["improvement_score"],
        "outcome": result["outcome"],
        "recommendation": result["recommendation"],
        "detailed_scores": result["question_scores"],
        "weights_applied": result["weights_applied"],
    }


# ========================= FINAL REPORT =========================

@app.post("/api/v1/report/generate", response_model=FinalReportResponse)
async def generate_final_report(session_id: str = Depends(vr_session_id)):
    session = await pipeline.require_session(session_id)
    end_time = session.get("end_time") or datetime.utcnow().isoformat()
    report = ensure_str_keys(build_report(session, end_time))
    await db_manager.save_final_report(session_id, report)
    await db_manager.update_session(
        session_id, {"status": "completed", "end_time": end_time, "has_report": True}
    )
    return report


async def _owned_report(session_id: str, token: Dict[str, Any]) -> Dict[str, Any]:
    session = await pipeline.require_session(session_id)
    ensure_can_access_user(token, session["user_id"])
    report = await db_manager.get_final_report(session_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@app.get("/api/v1/report/{session_id}")
async def get_final_report(session_id: str, token: dict = Depends(require_token)):
    return await _owned_report(session_id, token)


@app.get("/api/v1/report/{session_id}/pdf")
async def download_report_pdf(session_id: str, token: dict = Depends(require_token)):
    report = await _owned_report(session_id, token)
    return Response(
        await generate_pdf_report(report),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=therapy_report_{quote(session_id)}.pdf"},
    )


# ========================= STATISTICS =========================

@app.get("/api/v1/stats/overview", dependencies=[Depends(get_current_admin)])
async def get_system_statistics():
    return await db_manager.get_system_statistics()


@app.get("/api/v1/stats/user/{user_id}")
async def get_user_statistics(user_id: str, token: dict = Depends(require_token)):
    ensure_can_access_user(token, user_id)
    return await db_manager.get_user_statistics(user_id)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, log_level="info")
