from collections.abc import Callable
import logging
import re
import numpy as np
import open_clip
from PIL import Image
import torch
import torch.nn.functional as F

logger = logging.getLogger("clip_search.embedding")


class Embedder:
    """Singleton wrapper for OpenCLIP model and tokenizer.

    Guarantees L2-normalization for cosine similarity.
    """

    def __init__(
        self,
        model_name: str = "ViT-B-32",
        pretrained: str = "laion2b_s34b_b79k",
        device: str = "cuda",
    ) -> None:
        self.model_name = model_name
        self.pretrained = pretrained
        self.model_id = f"{model_name}:{pretrained}"

        # Check CUDA availability fallback
        if device == "cuda" and not torch.cuda.is_available():
            logger.warning("CUDA requested but not available. Falling back to CPU.")
            self.device = "cpu"
        else:
            self.device = device

        logger.info(f"Loading OpenCLIP model '{self.model_id}' on device '{self.device}'...")
        self.model, _, self.preprocess = open_clip.create_model_and_transforms(
            model_name,
            pretrained=pretrained,
            device=self.device,
        )
        self.model.eval()
        self.tokenizer = open_clip.get_tokenizer(model_name)

        # Determine embedding dimension
        with torch.inference_mode():
            dummy = self.tokenizer(["test"]).to(self.device)
            dummy_out = self.model.encode_text(dummy)
            self._dim = dummy_out.shape[-1]

        logger.info(f"Loaded '{self.model_id}' successfully. Embedding dimension: {self._dim}")

    @property
    def dim(self) -> int:
        return self._dim

    @staticmethod
    def _clean_query_text(raw_query: str) -> tuple[str, str]:
        """Cleans and isolates core visual concepts from a user natural language query."""
        q = raw_query.strip().lower()
        # Strip extraneous surrounding punctuation
        q = re.sub(r'^[,\.\?!;:"\']+|[,\.\?!;:"\']+$', '', q).strip()

        # Strip common search intent prefixes
        prefixes = [
            "show me photos of ", "show me pictures of ", "show me a photo of ",
            "show me an image of ", "show me images of ", "show me ",
            "find photos of ", "find pictures of ", "find a photo of ",
            "find an image of ", "find images of ", "find ",
            "photo of ", "photos of ", "photograph of ", "photographs of ",
            "picture of ", "pictures of ", "image of ", "images of ",
        ]
        cleaned = q
        for p in prefixes:
            if cleaned.startswith(p):
                cleaned = cleaned[len(p):].strip()
                break

        # Core noun phrase without leading articles
        core = cleaned
        for art in ["a ", "an ", "the "]:
            if core.startswith(art):
                core = core[len(art):].strip()
                break

        return cleaned, core

    def encode_query(self, query: str) -> np.ndarray:
        """Encodes a user natural language search query using prompt ensembling.

        Averages L2-normalized embeddings of diverse visual prompt templates (e.g.,
        'a photo of ...', 'a picture of ...') to bridge domain shift between user text
        and photographic image features, returning a unit float32 vector of shape (dim,).
        """
        if not query or not query.strip():
            return np.zeros(self._dim, dtype=np.float32)

        cleaned, core = self._clean_query_text(query)
        prompts = [
            query.strip(),
            cleaned,
            f"a photo of {core}",
            f"a photograph of {core}",
            f"a picture of {core}",
            f"a clear photo of {core}",
            f"a scenic photo of {core}",
        ]
        # Deduplicate while preserving order
        unique_prompts = list(dict.fromkeys(p for p in prompts if p))

        tokens = self.tokenizer(unique_prompts).to(self.device)
        with torch.inference_mode():
            features = self.model.encode_text(tokens)
            features = F.normalize(features, dim=-1)
            mean_feature = torch.mean(features, dim=0, keepdim=True)
            mean_feature = F.normalize(mean_feature, dim=-1)
            return mean_feature.cpu().numpy()[0].astype(np.float32)

    def encode_text(self, texts: list[str]) -> np.ndarray:
        """Encodes a list of text strings into L2-normalized float32 vectors of shape (N, dim)."""
        if not texts:
            return np.empty((0, self._dim), dtype=np.float32)

        tokens = self.tokenizer(texts).to(self.device)
        with torch.inference_mode():
            features = self.model.encode_text(tokens)
            features = F.normalize(features, dim=-1)
            return features.cpu().numpy().astype(np.float32)

    def encode_images(self, images: list[Image.Image], multi_crop: bool = True) -> np.ndarray:
        """Encodes a list of PIL Images into L2-normalized float32 vectors of shape (N, dim).

        When multi_crop is True, generates multi-crop embeddings for tall screenshots or panoramas
        to counter centre-crop information loss.
        """
        if not images:
            return np.empty((0, self._dim), dtype=np.float32)

        vectors: list[np.ndarray] = []
        with torch.inference_mode():
            for img in images:
                if multi_crop:
                    w, h = img.size
                    if h / max(1, w) >= 1.6:
                        # Tall screenshot: extract top, center, and bottom crops
                        crop_h = int(w * 1.33)
                        top = img.crop((0, 0, w, min(h, crop_h)))
                        mid_y = max(0, (h - crop_h) // 2)
                        mid = img.crop((0, mid_y, w, min(h, mid_y + crop_h)))
                        bot = img.crop((0, max(0, h - crop_h), w, h))
                        crops = [top, mid, bot]
                    elif w / max(1, h) >= 1.8:
                        # Panoramic image: extract left, center, and right crops
                        crop_w = int(h * 1.33)
                        left = img.crop((0, 0, min(w, crop_w), h))
                        mid_x = max(0, (w - crop_w) // 2)
                        mid = img.crop((mid_x, 0, min(w, mid_x + crop_w), h))
                        right = img.crop((max(0, w - crop_w), 0, w, h))
                        crops = [left, mid, right]
                    else:
                        crops = [img]
                else:
                    crops = [img]

                tensors = torch.stack([self.preprocess(c) for c in crops]).to(self.device)
                crop_features = self.model.encode_image(tensors)
                crop_features = F.normalize(crop_features, dim=-1)

                # Mean-pool crop features and re-normalize to unit length
                pooled = torch.mean(crop_features, dim=0, keepdim=True)
                pooled = F.normalize(pooled, dim=-1)
                vectors.append(pooled.cpu().numpy().astype(np.float32))

        return np.vstack(vectors)

