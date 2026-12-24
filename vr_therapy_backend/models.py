"""
Pydantic Models for Lumora API
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class SimulationType(str, Enum):
    RELAXATION = "Relaxation and Stress Relief"
    EXPOSURE = "Exposure Therapy"
    CBT = "Cognitive Behavioral Therapy (CBT)"
    MINDFULNESS = "Mindfulness and Focus Training"
    PHYSICAL_REHAB = "Physical Rehabilitation"
    SOCIAL = "Social Interaction Simulation"
    EMOTION = "Emotion and Behavior Monitoring"


class IntensityLevel(str, Enum):
    MILD = "mild"
    MODERATE = "moderate"
    HARD = "hard"
    EXTREME = "extreme"


class OutcomeType(str, Enum):
    RELIEVED_CALM = "relieved_calm"
    NORMAL = "normal"
    DOCTOR_REFERRAL = "doctor_referral"


# ========================= REQUEST MODELS =========================

class UserLoginRequest(BaseModel):
    name: str = Field(..., max_length=100, description="User's full name")
    user_id: str = Field(..., max_length=64, description="User's unique ID")

    @field_validator("name", "user_id")
    @classmethod
    def not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Please complete your profile: name and user ID are both required")
        return value


class TranscriptionRequest(BaseModel):
    session_id: str
    audio_base64: Optional[str] = None


class TherapyResponseRequest(BaseModel):
    session_id: str
    user_message: str


class SimulationDecision(BaseModel):
    session_id: str
    decision: str = Field(..., description="User's decision: 'OK' or 'No'")


class PostQuestionnaireRequest(BaseModel):
    answers: List[str] = Field(..., min_length=6, max_length=6, description="Answers to 6 post-session questions")

    @field_validator("answers")
    @classmethod
    def all_answered(cls, value: List[str]) -> List[str]:
        value = [answer.strip() for answer in value]
        if not all(value):
            raise ValueError("All 6 questions must be answered")
        return value


# ========================= RESPONSE MODELS =========================

class SessionCreateResponse(BaseModel):
    session_id: str
    user_id: str
    user_name: str
    message: str
    start_time: str
    access_token: str
    token_type: str = "bearer"


class TranscriptionResponse(BaseModel):
    session_id: str
    transcription: str
    session_ended: bool
    timestamp: str


class TherapyResponse(BaseModel):
    session_id: str
    response: str
    timestamp: str


class TaggingResponse(BaseModel):
    session_id: str
    tagged_messages: int
    conversation: List[Dict[str, Any]]


class AnalysisResponse(BaseModel):
    session_id: str
    analysis: Dict[str, Any]


class SimulationSelectionResponse(BaseModel):
    session_id: str
    simulation_available: bool
    simulation_type: Optional[str] = None
    intensity: Optional[str] = None
    message: str
    requested_simulation: Optional[str] = None
    available_simulation: Optional[str] = None


class SimulationConfirmResponse(BaseModel):
    session_id: str
    accepted: bool
    simulation_code: Optional[str] = None
    duration_minutes: Optional[int] = None
    message: str


class QuestionScore(BaseModel):
    question: int
    answer: str
    score: float


class QuestionnaireResponse(BaseModel):
    session_id: str
    final_score: float
    outcome: OutcomeType
    recommendation: str
    detailed_scores: List[QuestionScore]


class UserInfo(BaseModel):
    user_id: str
    user_name: str


class SessionInfo(BaseModel):
    session_id: str
    start_time: str
    end_time: str
    duration_minutes: float


class ConversationInfo(BaseModel):
    conversation_id: str
    messages: List[Dict[str, Any]]
    message_count: int


class SimulationInfo(BaseModel):
    type: str
    intensity: str
    code: str
    user_accepted: bool
    completed: bool


class FinalAssessment(BaseModel):
    # None when the session ended without a questionnaire
    score: Optional[float] = None
    improvement_score: Optional[float] = None
    outcome: str
    recommendation: str


class FinalReportResponse(BaseModel):
    report_id: str
    generated_at: str
    user_info: UserInfo
    session_info: SessionInfo
    conversation: ConversationInfo
    analysis: Dict[str, Any]
    simulation: SimulationInfo
    questionnaire: Dict[str, Any]
    final_assessment: FinalAssessment
    safety: Optional[Dict[str, Any]] = None
    summary: str


class HealthCheckResponse(BaseModel):
    status: str
    timestamp: str
    services: Dict[str, bool]
    models_loaded: Dict[str, bool]


class ServiceStats(BaseModel):
    total_requests: int
    success_count: int
    error_count: int
    average_response_time: float


class SystemStatistics(BaseModel):
    total_users: int
    total_sessions: int
    active_sessions: int
    completed_sessions: int
    total_conversations: int
    average_session_duration: float
    service_stats: Dict[str, ServiceStats]


# ========================= CONVERSATION MODELS =========================

class ConversationMessage(BaseModel):
    role: str = Field(..., description="Either 'user' or 'assistant'")
    content: str
    timestamp: str
    tags: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None


class ConversationThread(BaseModel):
    session_id: str
    messages: List[ConversationMessage]
    created_at: str
    updated_at: str


# ========================= LOG MODELS =========================

class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogEntry(BaseModel):
    timestamp: str
    level: LogLevel
    message: str
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    module: str
    details: Optional[Dict[str, Any]] = None


# ========================= DATABASE MODELS =========================

class UserDocument(BaseModel):
    user_id: str
    name: str
    email: Optional[str] = None
    created_at: str
    last_login: Optional[str] = None
    total_sessions: int = 0
    metadata: Dict[str, Any] = {}


class SessionDocument(BaseModel):
    session_id: str
    user_id: str
    user_name: str
    start_time: str
    end_time: Optional[str] = None
    status: str = "active"  # active, ended, completed
    conversation: List[Dict[str, Any]] = []
    conversation_id: Optional[str] = None
    analysis: Optional[Dict[str, Any]] = None
    simulation_selection: Optional[Dict[str, Any]] = None
    simulation_code: Optional[str] = None
    user_accepted_simulation: Optional[bool] = None
    simulation_completed: Optional[bool] = None
    simulation_end_time: Optional[str] = None
    post_questionnaire: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = {}


class ReportDocument(BaseModel):
    report_id: str
    session_id: str
    user_id: str
    generated_at: str
    report_data: Dict[str, Any]


class SimulationDocument(BaseModel):
    simulation_id: str
    simulation_type: SimulationType
    simulation_code: str
    description: str
    duration_minutes: int
    intensity_levels: List[IntensityLevel]
    vr_assets: Dict[str, Any]
    created_at: str
    updated_at: str


# ========================= API INTEGRATION MODELS =========================

class WhisperRequest(BaseModel):
    audio_data: bytes
    language: Optional[str] = "en"


class WhisperResponse(BaseModel):
    transcription: str
    language: str
    duration: float


class DeepSeekRequest(BaseModel):
    prompt: str
    max_tokens: int = 500
    temperature: float = 0.7


class DeepSeekResponse(BaseModel):
    response: str
    tokens_used: int


class ElevenLabsRequest(BaseModel):
    text: str
    voice_id: Optional[str] = None
    model_id: str = "eleven_monolingual_v1"


class ElevenLabsResponse(BaseModel):
    audio_data: bytes
    audio_size: int


# ========================= MODEL INFERENCE MODELS =========================

class MistralInferenceRequest(BaseModel):
    user_message: str
    conversation_history: List[Dict[str, str]]
    max_new_tokens: int = 256
    temperature: float = 0.7


class MistralInferenceResponse(BaseModel):
    response: str
    tokens_generated: int
    inference_time: float


class BERTTagRequest(BaseModel):
    text: str


class BERTTagResponse(BaseModel):
    tags: List[str]
    confidence_scores: Dict[str, float]


class T5AnalysisRequest(BaseModel):
    conversation: List[Dict[str, Any]]


class T5AnalysisResponse(BaseModel):
    underlying_cause: str
    conversation_summary: str
    aggregated_therapy_tags: List[str]


class CNNScoreRequest(BaseModel):
    question_number: int
    answer_text: str


class CNNScoreResponse(BaseModel):
    score: float
    confidence: float


# ========================= ERROR MODELS =========================

class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    timestamp: str
    session_id: Optional[str] = None


class ValidationError(BaseModel):
    field: str
    message: str
    value: Any
