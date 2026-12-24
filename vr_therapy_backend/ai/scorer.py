"""TextCNN: scores answers given in the person's own words."""

import asyncio
import logging
import threading
import time
from typing import Any, Dict, List

import torch
import torch.nn as nn
from transformers import BertTokenizer

from ai.base import ServiceUnavailable, _running_average
from config import settings

logger = logging.getLogger(__name__)


class AdvancedTextCNN(nn.Module):
    """
    Advanced Multi-Scale CNN for Text Analysis
    EXACT architecture from your training code
    """
    def __init__(self, vocab_size=30522, embed_dim=320, num_filters=128,
                 filter_sizes=[2, 3, 4, 5, 6, 7], dropout=0.25):
        super(AdvancedTextCNN, self).__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=0)
        self.convs = nn.ModuleList([
            nn.Conv1d(embed_dim, num_filters, fs, padding=fs // 2)
            for fs in filter_sizes
        ])
        self.batch_norms = nn.ModuleList([nn.BatchNorm1d(num_filters) for _ in filter_sizes])
        self.fc1 = nn.Linear(len(filter_sizes) * num_filters, 256)
        self.bn1 = nn.BatchNorm1d(256)
        self.dropout1 = nn.Dropout(dropout)
        self.fc2 = nn.Linear(256, 128)
        self.bn2 = nn.BatchNorm1d(128)
        self.dropout2 = nn.Dropout(dropout)
        self.fc3 = nn.Linear(128, 64)
        self.bn3 = nn.BatchNorm1d(64)
        self.dropout3 = nn.Dropout(dropout)
        self.fc_out = nn.Linear(64, 1)

    def forward(self, x):
        embedded = self.embedding(x)
        embedded = embedded.permute(0, 2, 1)
        conv_outputs = []
        for conv, bn in zip(self.convs, self.batch_norms):
            conv_out = torch.relu(conv(embedded))
            conv_out = bn(conv_out)
            pooled = torch.max(conv_out, dim=2)[0]
            conv_outputs.append(pooled)
        concat = torch.cat(conv_outputs, dim=1)
        x1 = torch.relu(self.bn1(self.fc1(concat)))
        x1 = self.dropout1(x1)
        x2 = torch.relu(self.bn2(self.fc2(x1)))
        x2 = self.dropout2(x2)
        x3 = torch.relu(self.bn3(self.fc3(x2)))
        x3 = self.dropout3(x3)
        output = torch.sigmoid(self.fc_out(x3)) * 10  # Output 0-10
        return output.squeeze()


class CNNScoringService:
    """Scores questionnaire answers with the custom Text CNN"""

    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.is_loaded = False
        self.device = "cpu"
        self.stats = {"total_scores": 0, "average_inference_time": 0.0}
        self.question_weights = settings.QUESTIONNAIRE_WEIGHTS
        self._lock = threading.Lock()

    async def load_model(self):
        await asyncio.to_thread(self._load)

    def _load(self):
        # The tagger is fine-tuned from bert-base-uncased, so its folder holds the
        # same vocabulary the CNN was trained with. No download is needed.
        self.tokenizer = BertTokenizer.from_pretrained(settings.BERT_MODEL_PATH)
        model = AdvancedTextCNN()
        state_dict = torch.load(
            f"{settings.CNN_MODEL_PATH}/advanced_cnn_final.pt",
            map_location=self.device, weights_only=True
        )
        model.load_state_dict(state_dict)
        self.model = model.to(self.device).eval()
        self.is_loaded = True
        logger.info(f"CNN model loaded on {self.device}")

    async def score_answer(self, question_number: int, answer_text: str) -> float:
        """Score one answer from 0 to 10. Raises rather than inventing a score."""
        if not self.is_loaded:
            raise ServiceUnavailable("CNN scoring model is not loaded")
        score = await asyncio.to_thread(self._score, answer_text)
        logger.info(f"Q{question_number}: {score:.2f}/10")
        return score

    def _score(self, answer_text: str) -> float:
        with self._lock:
            started = time.time()
            tokens = self.tokenizer(
                answer_text, padding="max_length", truncation=True,
                max_length=settings.CNN_MAX_LENGTH, return_tensors="pt"
            )
            with torch.no_grad():
                score = float(self.model(tokens["input_ids"].to(self.device)).item())
            _running_average(
                self.stats, "average_inference_time", "total_scores", time.time() - started
            )
            return round(max(0.0, min(10.0, score)), 2)

    async def calculate_final_score(self, question_scores: List[float]) -> float:
        """
        Calculate weighted final score.
        Input: 6 scores (0-10 each)
        Output: Final score (0-100)
        """
        if len(question_scores) != 6:
            raise ValueError("Must provide exactly 6 question scores")
        
        # Apply weights and convert to 0-100 scale
        weighted_sum = sum(
            (score * 10) * self.question_weights[i + 1]
            for i, score in enumerate(question_scores)
        )
        
        final_score = round(weighted_sum, 2)
        logger.info(f"Final Score: {final_score}/100")
        return final_score

    def check_health(self) -> bool:
        return self.is_loaded and self.model is not None
    
    def get_stats(self) -> Dict[str, Any]:
        return {
            "is_loaded": self.is_loaded,
            "device": self.device,
            "question_weights": self.question_weights,
            **self.stats
        }
    
    async def cleanup(self):
        self.model = None
        self.tokenizer = None
        self.is_loaded = False
