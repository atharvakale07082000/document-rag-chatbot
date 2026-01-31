import logging
import os
from faster_whisper import WhisperModel
from app.config import get_settings

logger = logging.getLogger(__name__)

class STTService:
    def __init__(self):
        self.model_size = "tiny" # Use tiny or base for speed on CPU/Mac
        self.model = None
        # Lazy load model
            
    def _load_model(self):
        if not self.model:
            logger.info(f"Loading Faster Whisper model: {self.model_size}")
            # Run on CPU with INT8 by default to be safe on Mac without heavy GPU setup
            # If user has M1/M2/M3, device="cpu" is still often best for reliable faster-whisper unless configured with CoreML
            # faster-whisper doesn't strictly support MPS out of box like PyTorch, primarily generic CPU/CUDA
            self.model = WhisperModel(self.model_size, device="cpu", compute_type="int8")
            logger.info("Faster Whisper model loaded")

    def transcribe(self, audio_path: str) -> str:
        self._load_model()
        segments, info = self.model.transcribe(audio_path, beam_size=5)
        
        logger.info(f"Detected language '{info.language}' with probability {info.language_probability}")
        
        text = ""
        for segment in segments:
            text += segment.text + " "
            
        return text.strip()

stt_service = STTService()
