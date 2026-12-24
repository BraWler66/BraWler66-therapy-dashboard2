"""
Configuration Settings for Lumora
"""

from pathlib import Path
from typing import List, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent
# The model folders sit next to the backend folder, so these defaults keep
# working if the project is moved or renamed.
PROJECT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application Settings
    APP_NAME: str = "Lumora"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False
    
    # Server Settings
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Database. A relative SQLite path starts at the backend folder.
    DATABASE_URL: str = "sqlite+aiosqlite:///data/therapy.db"
    
    # Model Paths (a relative path is resolved against the project folder)
    MISTRAL_BASE_MODEL: str = "mistralai/Mistral-7B-Instruct-v0.2"
    MISTRAL_MODEL_PATH: str = "Chat_bot (Mistralai)/chat_model"
    EMOTION_MODEL_PATH: str = "Emotion Reader (RoBERTa)/lumora_emotion"
    # The first tagger. The CNN still reads its vocabulary from this folder.
    BERT_MODEL_PATH: str = "Auto Tagger (Bert)/therapy_tagger_final"
    T5_MODEL_PATH: str = "AI Analyzer (T5)/model/ai_analyzer_model"
    CNN_MODEL_PATH: str = "Text CNN (custom)/advanced_confidence_model"

    # Set to false to skip the 7B chat model (it needs a CUDA GPU)
    LOAD_MISTRAL: bool = True
    # Where BERT, T5 and the CNN run: "auto", "cpu" or "cuda". Auto uses the
    # GPU only when it has room for them beside Mistral.
    AUX_MODEL_DEVICE: str = "auto"

    # Models that run on this computer: the chat model, speech recognition and
    # the voice. They are used when their files exist (see LOCAL_AI.md).
    LOCAL_MODELS_DIR: str = "local_models"
    # Layers of the chat model on the GPU. Unset lets llama.cpp decide what fits.
    LLAMA_GPU_LAYERS: Optional[int] = None
    LOCAL_VOICE: str = "af_heart"
    LOCAL_VOICE_SPEED: float = 0.92

    # Security. Both must be set in .env; see .env.example
    JWT_SECRET_KEY: Optional[str] = None
    ADMIN_ACCESS_CODE: Optional[str] = None
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    ADMIN_CREDENTIAL_HOURS: int = 24
    # When true, every VR call must carry the token returned by VR login
    VR_AUTH_REQUIRED: bool = False
    # When true, an unknown user ID is registered on its first VR login
    VR_AUTO_REGISTER: bool = True
    # When true, people can enter the website with only a name. This browser then
    # remembers them for VISITOR_DAYS; a name alone never opens an existing account.
    WEB_NAME_ENTRY: bool = True
    VISITOR_DAYS: int = 90

    # API Keys
    OPENAI_API_KEY: Optional[str] = None  # For Whisper
    DEEPSEEK_API_KEY: Optional[str] = None
    ELEVENLABS_API_KEY: Optional[str] = None
    
    # ElevenLabs Settings
    ELEVENLABS_VOICE_ID: Optional[str] = None
    ELEVENLABS_MODEL_ID: str = "eleven_multilingual_v2"

    # Session Settings
    MAX_SESSION_DURATION_MINUTES: int = 120
    SESSION_TIMEOUT_MINUTES: int = 30
    MAX_CONVERSATION_LENGTH: int = 50
    
    # Model Inference Settings
    MISTRAL_MAX_TOKENS: int = 90  # a reply is spoken, so about 45 words at most
    MISTRAL_TEMPERATURE: float = 0.7
    
    T5_MAX_LENGTH: int = 256
    T5_NUM_BEAMS: int = 4
    
    # How sure the emotion reader must be to name one of 32 feelings, or else its
    # group (such as anxiety). Below that it names nothing. Chosen on validation data.
    EMOTION_THRESHOLD: float = 0.6
    # Calling a troubled message pleasant hurts more than saying nothing, so pleasant
    # words need more. This cut such mistakes from about 8% to 1% of unhappy messages.
    EMOTION_PLEASANT_THRESHOLD: float = 0.9
    
    CNN_MAX_LENGTH: int = 128
    
    # Questionnaire Weights
    QUESTIONNAIRE_WEIGHTS: dict = {
        1: 0.20,  # Overall experience
        2: 0.15,  # Health feeling
        3: 0.25,  # Mental state improvement
        4: 0.20,  # Handling challenges
        5: 0.10,  # Emotions/feelings
        6: 0.10   # Unmet expectations
    }
    
    # Scoring Thresholds
    SCORE_EXCELLENT_THRESHOLD: float = 80.0
    SCORE_NORMAL_THRESHOLD: float = 50.0
    
    # Simulation Settings
    SIMULATION_DURATION_MINUTES: int = 2
    # Simulations that exist in the web version. Add one only once its scene is
    # built and approved by a mental health professional.
    AVAILABLE_SIMULATIONS: List[str] = ["Relaxation and Stress Relief"]
    # Simulations that exist in the headset app: the shore, the lake of stars
    # and the forest stream.
    HEADSET_SIMULATIONS: List[str] = [
        "Relaxation and Stress Relief",
        "Mindfulness and Focus Training",
        "Cognitive Behavioral Therapy (CBT)",
    ]
    DEFAULT_SIMULATION_CODE: str = "VR_RELAXATION_DEFAULT"
    
    # Logging Settings
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_FILE: str = "logs/vr_therapy.log"
    LOG_MAX_BYTES: int = 10485760  # 10MB
    LOG_BACKUP_COUNT: int = 5
    
    # CORS Settings
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "https://therapy-dashboard-seven.vercel.app",
    ]
    CORS_CREDENTIALS: bool = True
    CORS_METHODS: list = ["*"]
    CORS_HEADERS: list = ["*"]
    
    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_PER_MINUTE: int = 60
    LOGIN_RATE_LIMIT_PER_MINUTE: int = 10
    
    # Cache Settings
    CACHE_ENABLED: bool = True
    CACHE_TTL_SECONDS: int = 3600
    
    # WebSocket Settings
    WS_HEARTBEAT_INTERVAL: int = 30
    WS_MAX_CONNECTIONS: int = 100

    # Shown when a user is at risk. Confirm these numbers before each deployment.
    CRISIS_RESOURCES: str = (
        "In Pakistan, call 1122 for emergency services, or the Rozan counselling "
        "helpline on 0304 111 1741. Elsewhere, call your local emergency number."
    )

    # Audio is held in memory only, never written to disk
    MAX_AUDIO_MB: int = 10

    def model_post_init(self, _context) -> None:
        for name in (
            "MISTRAL_MODEL_PATH", "EMOTION_MODEL_PATH", "BERT_MODEL_PATH", "T5_MODEL_PATH", "CNN_MODEL_PATH",
            "LOCAL_MODELS_DIR",
        ):
            path = Path(getattr(self, name))
            if not path.is_absolute():
                setattr(self, name, str(PROJECT_DIR / path))
        prefix, separator, database = self.DATABASE_URL.partition(":///")
        if prefix.startswith("sqlite") and database and database != ":memory:":
            if not Path(database).is_absolute():
                database = (BACKEND_DIR / database).as_posix()
            self.DATABASE_URL = f"{prefix}{separator}{database}"
        log_file = Path(self.LOG_FILE)
        if not log_file.is_absolute():
            self.LOG_FILE = str(BACKEND_DIR / log_file)


# Initialize settings
settings = Settings()


def validate_settings():
    """Return (errors, warnings) for settings that would limit the system."""
    errors = []
    warnings = []

    for label, path in (
        ("Mistral adapter", settings.MISTRAL_MODEL_PATH),
        ("Emotion reader", settings.EMOTION_MODEL_PATH),
        ("BERT vocabulary", settings.BERT_MODEL_PATH),
        ("T5 analyzer", settings.T5_MODEL_PATH),
        ("CNN scorer", settings.CNN_MODEL_PATH),
    ):
        if not Path(path).is_dir():
            errors.append(f"{label} path not found: {path}")

    if not settings.JWT_SECRET_KEY:
        warnings.append("JWT_SECRET_KEY not set - logins will be lost on every restart")
    if not settings.ADMIN_ACCESS_CODE:
        warnings.append("ADMIN_ACCESS_CODE not set - new admin accounts cannot be created")
    if not settings.OPENAI_API_KEY:
        warnings.append("OPENAI_API_KEY not set - speech is recognised only if the local model is installed")
    if not settings.DEEPSEEK_API_KEY:
        warnings.append("DEEPSEEK_API_KEY not set - replies are not refined and simulations use the rule table")
    if not settings.ELEVENLABS_API_KEY:
        warnings.append("ELEVENLABS_API_KEY not set - replies are spoken only if the local voice is installed")

    return errors, warnings


# API Endpoint Documentation
API_ENDPOINTS = {
    "health": {
        "path": "/health",
        "method": "GET",
        "description": "Health check for all services"
    },
    "user_login": {
        "path": "/api/v1/user/login",
        "method": "POST",
        "description": "User login and session creation"
    },
    "transcribe": {
        "path": "/api/v1/conversation/transcribe",
        "method": "POST",
        "description": "Transcribe audio from VR microphone"
    },
    "respond": {
        "path": "/api/v1/conversation/respond",
        "method": "POST",
        "description": "Generate therapy response"
    },
    "speak": {
        "path": "/api/v1/conversation/speak",
        "method": "POST",
        "description": "Convert text to speech"
    },
    "complete_flow": {
        "path": "/api/v1/conversation/complete",
        "method": "POST",
        "description": "Complete conversation flow (transcribe -> respond -> speak)"
    },
    "tag_conversation": {
        "path": "/api/v1/analysis/tag-conversation",
        "method": "POST",
        "description": "Apply BERT-based tags to conversation"
    },
    "analyze": {
        "path": "/api/v1/analysis/analyze",
        "method": "POST",
        "description": "Analyze conversation with T5"
    },
    "select_simulation": {
        "path": "/api/v1/simulation/select",
        "method": "POST",
        "description": "Select simulation type and intensity"
    },
    "confirm_simulation": {
        "path": "/api/v1/simulation/confirm",
        "method": "POST",
        "description": "Confirm user's simulation decision"
    },
    "submit_questionnaire": {
        "path": "/api/v1/questionnaire/submit",
        "method": "POST",
        "description": "Submit post-session questionnaire"
    },
    "generate_report": {
        "path": "/api/v1/report/generate",
        "method": "POST",
        "description": "Generate final session report"
    },
    "logs_stream": {
        "path": "/logs/stream",
        "method": "GET",
        "description": "Stream live logs (SSE)"
    },
    "logs_websocket": {
        "path": "/ws/logs",
        "method": "WebSocket",
        "description": "Stream live logs (WebSocket)"
    }
}


# Question Templates
POST_QUESTIONNAIRE_QUESTIONS = [
    "How would you rate your overall experience with the session?",
    "How do you feel about your health after the session?",
    "Did the immersive session help improve your mental state?",
    "How well do you feel you can handle challenges now?",
    "What emotions or feelings do you associate with your experience?",
    "Do you feel any aspects of the session did not meet your expectations?"
]

# Answers offered in the headset, best first. They have fixed scores because the CNN
# misreads many short answers: it gives "Fear and frustration" 9.3 out of 10.
POST_QUESTIONNAIRE_CHOICES = [
    ["It was wonderful and calming", "It was good, I felt comfortable", "It was okay",
     "It was not very good", "It was a bad experience"],
    ["I feel calm and well", "I feel a little better", "I feel the same as before",
     "I feel tired and heavy", "I feel worse than before"],
    ["Yes, my mind feels much calmer", "Yes, it helped me a little", "I am not sure it helped",
     "No, I still feel anxious", "No, I feel more stressed now"],
    ["I feel ready to handle them", "I can handle most of them", "I can handle some of them",
     "I still feel overwhelmed", "I feel I cannot handle anything"],
    ["Peace, relief and hope", "Calm", "Mixed feelings", "Sadness and worry",
     "Fear and frustration"],
    ["No, everything was good", "No, it was what I expected", "Only small things",
     "Yes, some parts did not help me", "Yes, it was disappointing"],
]


def choice_score(question_number: int, answer: str):
    """Score out of 10 for a listed answer, or None when the answer is free speech."""
    choices = [c.lower() for c in POST_QUESTIONNAIRE_CHOICES[question_number - 1]]
    text = answer.strip().rstrip(".").lower()
    return 10.0 - 2.5 * choices.index(text) if text in choices else None
