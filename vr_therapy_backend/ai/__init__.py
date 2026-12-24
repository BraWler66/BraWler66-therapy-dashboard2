"""
The AI models. Each has its own file, and one shared instance is made here:

    from ai import emotion_service
"""

import os

# Only PyTorch is used. Without this, transformers also imports TensorFlow when it is
# installed, and a TensorFlow/protobuf mismatch then stops RoBERTa and T5 from loading.
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("USE_FLAX", "0")

from ai.analyzer import T5AnalyzerService  # noqa: E402
from ai.base import ServiceUnavailable  # noqa: E402,F401
from ai.conversation import SYSTEM_PROMPT, MistralService, one_thought  # noqa: E402,F401
from ai.deepseek import DeepSeekService  # noqa: E402
from ai.emotion import EmotionReaderService  # noqa: E402
from ai.scorer import CNNScoringService  # noqa: E402
from ai.speech import ElevenLabsService, WhisperService  # noqa: E402

mistral_service = MistralService()
emotion_service = EmotionReaderService()
t5_analyzer_service = T5AnalyzerService()
cnn_scoring_service = CNNScoringService()
whisper_service = WhisperService()
deepseek_service = DeepSeekService()
elevenlabs_service = ElevenLabsService()
