import logging
from pathlib import Path
from typing import BinaryIO
from PIL import Image, ImageFile, ImageOps

logger = logging.getLogger("clip_search.thumbs")

# Prevent loading truncated images silently unless configured
ImageFile.LOAD_TRUNCATED_IMAGES = False

try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pass



def decode_image_safe(image_path: Path | BinaryIO) -> Image.Image:
    """Decodes an image, applies EXIF transposition, and normalizes to RGB.

    Handles transparency (RGBA, LA, P with transparency) by compositing over white.
    """
    with Image.open(image_path) as img:
        # 1. Apply EXIF orientation
        img = ImageOps.exif_transpose(img) or img

        # 2. Handle transparency / color modes
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            img = img.convert("RGBA")
            background = Image.new("RGBA", img.size, (255, 255, 255, 255))
            composite = Image.alpha_composite(background, img)
            return composite.convert("RGB")
        elif img.mode != "RGB":
            return img.convert("RGB")
        else:
            return img.copy()


def generate_thumbnail(
    image_path: Path,
    output_path: Path,
    max_edge: int = 512,
    quality: int = 80,
) -> tuple[int, int]:
    """Generates a JPEG thumbnail with max edge bounded by max_edge.

    Returns the full-resolution (width, height) as displayed, i.e. after EXIF rotation,
    so portrait phone photos are not recorded as landscape.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rgb_img = decode_image_safe(image_path)
    orig_width, orig_height = rgb_img.size
    rgb_img.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
    rgb_img.save(output_path, "JPEG", quality=quality, optimize=True)

    return orig_width, orig_height
