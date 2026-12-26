import logging
from pathlib import Path
import easyocr
import numpy as np
import torch

from app.thumbs import decode_image_safe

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
        # Decode here instead of passing the path: EasyOCR opens files with OpenCV, which on
        # Windows cannot read paths containing characters such as "à" or "ệ"
        rgb = np.asarray(decode_image_safe(image_path).convert("RGB"))
        bgr = np.ascontiguousarray(rgb[:, :, ::-1])
        results = self.reader.readtext(bgr, detail=0, batch_size=16)
        return " ".join(results).strip()
