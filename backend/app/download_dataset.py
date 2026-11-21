import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import logging
from pathlib import Path
import time
import urllib.request
import zipfile

from app.config import settings
from app.db import get_connection, init_db
from app.embedding import Embedder
from app.index import NumpyIndex
from app.ingest import IngestService

logger = logging.getLogger("clip_search.download")

# High-quality diverse image URLs from curated public domain & CC0 sources (Unsplash / Wikimedia)
CURATED_IMAGE_URLS = [
    # Nature & Landscapes
    ("mountain_sunset.jpg", "https://images.unsplash.com/photo-1506744038136-46273834b3fb?w=1080&q=80"),
    ("tropical_beach.jpg", "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=1080&q=80"),
    ("snowy_forest.jpg", "https://images.unsplash.com/photo-1483921020237-2ff51e8e4b22?w=1080&q=80"),
    ("autumn_leaves.jpg", "https://images.unsplash.com/photo-1507272931001-fc06c17e4f43?w=1080&q=80"),
    ("desert_dunes.jpg", "https://images.unsplash.com/photo-1509316975850-ff9c5deb0cd9?w=1080&q=80"),
    ("northern_lights.jpg", "https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?w=1080&q=80"),
    ("waterfall_valley.jpg", "https://images.unsplash.com/photo-1432405972618-c60b0225b8f9?w=1080&q=80"),
    ("green_canyon.jpg", "https://images.unsplash.com/photo-1469854523086-cc02fe5d8800?w=1080&q=80"),
    ("lavender_field.jpg", "https://images.unsplash.com/photo-1500651230702-0e2d8a49d4ad?w=1080&q=80"),

    # Animals & Wildlife
    ("golden_retriever.jpg", "https://images.unsplash.com/photo-1552053831-71594a27632d?w=1080&q=80"),
    ("sleeping_cat.jpg", "https://images.unsplash.com/photo-1514888286974-6c03e2ca1dba?w=1080&q=80"),
    ("wild_lion.jpg", "https://images.unsplash.com/photo-1546182990-dffeafbe841d?w=1080&q=80"),
    ("perched_eagle.jpg", "https://images.unsplash.com/photo-1510798831971-661eb04b3739?w=1080&q=80"),
    ("swimming_turtle.jpg", "https://images.unsplash.com/photo-1508873535684-277a3cbcc4e8?w=1080&q=80"),
    ("fox_in_snow.jpg", "https://images.unsplash.com/photo-1516934024742-b461fba47600?w=1080&q=80"),
    ("playful_puppy.jpg", "https://images.unsplash.com/photo-1583511655857-d19b40a7a54e?w=1080&q=80"),
    ("two_yellow_birds.jpg", "https://images.unsplash.com/photo-1444464666168-49d633b86797?w=1080&q=80"),
    ("grazing_horses.jpg", "https://images.unsplash.com/photo-1534447677768-be436bb09401?w=1080&q=80"),
    ("butterfly_on_flower.jpg", "https://images.unsplash.com/photo-1490750967868-88aa4486c946?w=1080&q=80"),

    # Architecture & Cities
    ("eiffel_tower_paris.jpg", "https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=1080&q=80"),
    ("modern_skyscraper.jpg", "https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?w=1080&q=80"),
    ("golden_gate_bridge.jpg", "https://images.unsplash.com/photo-1501594907352-04cda38ebc29?w=1080&q=80"),
    ("futuristic_building.jpg", "https://images.unsplash.com/photo-1513694203232-719a280e022f?w=1080&q=80"),
    ("tokyo_neon_street.jpg", "https://images.unsplash.com/photo-1503899036084-c55cdd92da26?w=1080&q=80"),
    ("minimalist_interior.jpg", "https://images.unsplash.com/photo-1513519245088-0e12902e5a38?w=1080&q=80"),
    ("cozy_coffee_shop.jpg", "https://images.unsplash.com/photo-1501339847302-ac426a4a7cbb?w=1080&q=80"),
    ("ancient_temple.jpg", "https://images.unsplash.com/photo-1548013146-72479768bada?w=1080&q=80"),
    ("glass_greenhouse.jpg", "https://images.unsplash.com/photo-1585320806297-9794b3e4eeae?w=1080&q=80"),

    # Technology & Workspaces
    ("laptop_coffee_desk.jpg", "https://images.unsplash.com/photo-1498050108023-c5249f4df085?w=1080&q=80"),
    ("coding_terminal_monitor.jpg", "https://images.unsplash.com/photo-1555066931-4365d14bab8c?w=1080&q=80"),
    ("vintage_camera.jpg", "https://images.unsplash.com/photo-1516035069371-29a1b244cc32?w=1080&q=80"),
    ("headphones_and_music.jpg", "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=1080&q=80"),
    ("smartphone_in_hand.jpg", "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=1080&q=80"),
    ("drone_in_sky.jpg", "https://images.unsplash.com/photo-1527977966376-1c8408f9f108?w=1080&q=80"),
    ("server_room_rack.jpg", "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?w=1080&q=80"),
    ("mechanical_keyboard.jpg", "https://images.unsplash.com/photo-1587829741301-dc798b83add3?w=1080&q=80"),
    ("robot_hand_ai.jpg", "https://images.unsplash.com/photo-1485827404703-89b55fcc595e?w=1080&q=80"),

    # Vehicles & Transportation
    ("red_sports_car.jpg", "https://images.unsplash.com/photo-1503376780353-7e6692767b70?w=1080&q=80"),
    ("vintage_classic_car.jpg", "https://images.unsplash.com/photo-1533473359331-0135ef1b58bf?w=1080&q=80"),
    ("motorcycle_on_highway.jpg", "https://images.unsplash.com/photo-1558981403-c5f9899a28bc?w=1080&q=80"),
    ("cyclist_city_street.jpg", "https://images.unsplash.com/photo-1485965120184-e220f721d03e?w=1080&q=80"),
    ("high_speed_train.jpg", "https://images.unsplash.com/photo-1474487548417-781cb71495f3?w=1080&q=80"),
    ("sailboat_in_ocean.jpg", "https://images.unsplash.com/photo-1500930287596-c1ecaa373bb2?w=1080&q=80"),
    ("yellow_supercar.jpg", "https://images.unsplash.com/photo-1525609004556-c46c7d6cf023?w=1080&q=80"),

    # Food & Drink
    ("fresh_pasta_dish.jpg", "https://images.unsplash.com/photo-1551183053-bf91a1d81141?w=1080&q=80"),
    ("artisan_pizza.jpg", "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=1080&q=80"),
    ("gourmet_burger.jpg", "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=1080&q=80"),
    ("fresh_fruit_smoothie.jpg", "https://images.unsplash.com/photo-1502741224143-90386d7f8c82?w=1080&q=80"),
    ("espresso_latte_art.jpg", "https://images.unsplash.com/photo-1517256064527-09c73fc73e38?w=1080&q=80"),
    ("sushi_platter.jpg", "https://images.unsplash.com/photo-1579871494447-9811cf80d66c?w=1080&q=80"),
    ("chocolate_dessert.jpg", "https://images.unsplash.com/photo-1578985545062-69928b1d9587?w=1080&q=80"),
]


def download_single_image(filename: str, url: str, output_dir: Path) -> Path | None:
    dest = output_dir / filename
    if dest.exists() and dest.stat().st_size > 1000:
        return dest

    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = resp.read()
            if len(data) > 1000:
                with open(dest, "wb") as f:
                    f.write(data)
                return dest
    except Exception as e:
        logger.warning(f"Failed to download {filename} from {url}: {e}")
        return None


def download_picsum_batch(output_dir: Path, count: int = 1000, max_workers: int = 12) -> list[Path]:
    """Downloads randomly sampled high-resolution photographs from Picsum."""
    output_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"Downloading {count} random high-res photos from Picsum into {output_dir}...")

    downloaded: list[Path] = []
    tasks = []
    for i in range(1, count + 1):
        filename = f"photo_{i:04d}.jpg"
        seed = 100 + i * 7
        url = f"https://picsum.photos/seed/{seed}/1080/720"
        tasks.append((filename, url))

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(download_single_image, filename, url, output_dir): filename
            for filename, url in tasks
        }
        done_count = 0
        for future in as_completed(futures):
            res = future.result()
            if res:
                downloaded.append(res)
            done_count += 1
            if done_count % 100 == 0:
                logger.info(f"Picsum download progress: {done_count}/{count} complete...")

    logger.info(f"Downloaded {len(downloaded)} / {count} Picsum photos successfully.")
    return downloaded


def download_coco_val2017(output_dir: Path) -> Path:
    """Downloads the official MS-COCO 2017 validation dataset (5,000 images, ~777MB) and unzips."""
    coco_dir = output_dir / "coco"
    coco_dir.mkdir(parents=True, exist_ok=True)

    # Check if already downloaded
    existing_images = list(coco_dir.glob("*.jpg"))
    if len(existing_images) >= 4900:
        logger.info(f"MS-COCO val2017 already downloaded ({len(existing_images)} images found).")
        return coco_dir

    url = "http://images.cocodataset.org/zips/val2017.zip"
    zip_path = output_dir / "val2017.zip"

    logger.info(f"Downloading MS-COCO 2017 Validation dataset (~777 MB) from {url}...")
    headers = {"User-Agent": "Mozilla/5.0"}
    req = urllib.request.Request(url, headers=headers)

    start_time = time.perf_counter()
    with urllib.request.urlopen(req) as resp, open(zip_path, "wb") as out_file:
        total_size = int(resp.headers.get("Content-Length", 0))
        downloaded_bytes = 0
        last_log = time.time()

        while chunk := resp.read(1024 * 1024):  # 1MB chunks
            out_file.write(chunk)
            downloaded_bytes += len(chunk)
            if time.time() - last_log > 5:
                mb_downloaded = downloaded_bytes / (1024 * 1024)
                total_mb = total_size / (1024 * 1024) if total_size else 0
                pct = (downloaded_bytes / total_size * 100) if total_size else 0
                logger.info(f"COCO download progress: {mb_downloaded:.1f} / {total_mb:.1f} MB ({pct:.1f}%)...")
                last_log = time.time()

    dl_duration = time.perf_counter() - start_time
    logger.info(f"COCO zip downloaded in {dl_duration:.1f}s. Extracting 5,000 images to {coco_dir}...")

    with zipfile.ZipFile(zip_path, "r") as zf:
        # Flatten extraction: files inside zip are in val2017/000000xxxxxx.jpg
        for member in zf.namelist():
            if member.endswith(".jpg"):
                filename = Path(member).name
                with zf.open(member) as source, open(coco_dir / filename, "wb") as target:
                    target.write(source.read())

    # Remove zip to free 777 MB disk space
    try:
        zip_path.unlink()
        logger.info("Removed temporary val2017.zip archive.")
    except Exception:
        pass

    logger.info(f"MS-COCO val2017 extraction complete! 5,000 images ready in {coco_dir}")
    return coco_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Download diverse photography collections for CLIP search")
    parser.add_argument("--coco", action="store_true", help="Download MS-COCO 2017 validation dataset (5,000 images)")
    parser.add_argument("--picsum-count", type=int, default=1000, help="Number of random high-res photos to download")
    parser.add_argument("--output", type=str, default="data/library", help="Base destination folder")
    args = parser.parse_args()

    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    base_dir = Path(args.output).resolve()
    base_dir.mkdir(parents=True, exist_ok=True)

    # 1. Download Picsum batch
    if args.picsum_count > 0:
        photos_dir = base_dir / "photos"
        download_picsum_batch(photos_dir, count=args.picsum_count)

    # 2. Download MS-COCO if requested
    if args.coco:
        download_coco_val2017(base_dir)

    print("\n[OK] All downloads complete!")


if __name__ == "__main__":
    main()
