import logging
from pathlib import Path
import easyocr
import torch

logger = logging.getLogger("clip_search.ocr")


class OcrEngine:
    """Singleton wrapper for EasyOCR running on GPU/CPU."""

    def __init__(self, languages: list[str] | None = None, use_gpu: bool = True) -> None:
        self.languages = languages or ["en"]
        self.use_gpu = use_gpu and torch.cuda.is_available()
        logger.info(f"Initializing EasyOCR with languages {self.languages} (GPU: {self.use_gpu})...")
        self.reader = easyocr.Reader(self.languages, gpu=self.use_gpu, verbose=False)
        logger.info("EasyOCR initialized successfully.")

    def extract_text(self, image_path: Path) -> str:
        """Extracts text content from image file. Returns space-separated text."""
        try:
            results = self.reader.readtext(str(image_path), detail=0)
            return " ".join(results).strip()
        except Exception as e:
            logger.warning(f"OCR failed for {image_path}: {e}")
            return ""
