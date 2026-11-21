from pathlib import Path
from PIL import Image
from app.thumbs import generate_thumbnail


def test_thumbnail_generation_and_transparency(tmp_path: Path) -> None:
    # Create test image with RGBA transparency
    orig_path = tmp_path / "transparent_sample.png"
    img = Image.new("RGBA", (1024, 768), (255, 0, 0, 128))
    img.save(orig_path, "PNG")

    thumb_path = tmp_path / "thumb.jpg"
    orig_w, orig_h = generate_thumbnail(
        image_path=orig_path,
        output_path=thumb_path,
        max_edge=512,
        quality=85,
    )

    assert (orig_w, orig_h) == (1024, 768)
    assert thumb_path.exists()

    with Image.open(thumb_path) as thumb_img:
        assert thumb_img.format == "JPEG"
        assert thumb_img.mode == "RGB"
        assert max(thumb_img.size) <= 512
