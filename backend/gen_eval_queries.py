import json
from pathlib import Path
import sqlite3
import sys

OUTPUT = Path("eval/queries.json")
if OUTPUT.exists() and "--force" not in sys.argv:
    sys.exit(f"{OUTPUT} already exists. Run again with --force to replace it, which discards any edits.")

conn = sqlite3.connect("data/app.db")
c = conn.cursor()
paths = {r[0] for r in c.execute("SELECT path FROM images WHERE status = 'active'").fetchall()}

# Build queries mapping to actual library images
eval_queries = [
    {"query": "red sports car", "relevant": ["photos/red_sports_car.jpg", "photos/yellow_supercar.jpg"]},
    {"query": "golden retriever dog", "relevant": ["photos/golden_retriever.jpg", "photos/playful_puppy.jpg"]},
    {"query": "sleeping cat", "relevant": ["photos/sleeping_cat.jpg"]},
    {"query": "coffee cup laptop desk workspace", "relevant": ["photos/laptop_coffee_desk.jpg", "photos/cozy_coffee_shop.jpg"]},
    {"query": "delicious artisan pizza", "relevant": ["photos/artisan_pizza.jpg"]},
    {"query": "butterfly on flower", "relevant": ["photos/butterfly_on_flower.jpg"]},
    {"query": "tropical beach ocean", "relevant": ["photos/tropical_beach.jpg", "photos/sailboat_in_ocean.jpg"]},
    {"query": "eiffel tower paris france", "relevant": ["photos/eiffel_tower_paris.jpg"]},
    {"query": "vintage camera", "relevant": ["photos/vintage_camera.jpg"]},
    {"query": "tokyo street neon night", "relevant": ["photos/tokyo_neon_street.jpg"]},
    {"query": "wild lion in nature", "relevant": ["photos/wild_lion.jpg"]},
    {"query": "snowy forest pine trees", "relevant": ["photos/snowy_forest.jpg", "photos/fox_in_snow.jpg"]},
    {"query": "mechanical keyboard computer setup", "relevant": ["photos/mechanical_keyboard.jpg"]},
    {"query": "coding terminal monitor code editor", "relevant": ["photos/coding_terminal_monitor.jpg"]},
    {"query": "fruit smoothie drink strawberries", "relevant": ["photos/fresh_fruit_smoothie.jpg"]},
    {"query": "swi prolog swish", "relevant": ["Exp-11.png", "Exp-11-2.png", "Screenshot 2026-06-24 111638.png"]},
    {"query": "cyclist riding bicycle on city street", "relevant": ["photos/cyclist_city_street.jpg"]},
    {"query": "waterfall flowing in valley", "relevant": ["photos/waterfall_valley.jpg"]},
    {"query": "fresh sushi platter sashimi", "relevant": ["photos/sushi_platter.jpg"]},
    {"query": "desert sand dunes sunny day", "relevant": ["photos/desert_dunes.jpg"]},
    {"query": "drone flying in sky", "relevant": ["photos/drone_in_sky.jpg"]},
    {"query": "espresso latte art cup", "relevant": ["photos/espresso_latte_art.jpg"]},
    {"query": "chocolate cake dessert sweet", "relevant": ["photos/chocolate_dessert.jpg"]},
    {"query": "ancient temple architecture ruins", "relevant": ["photos/ancient_temple.jpg"]},
    {"query": "swimming sea turtle in clear ocean water", "relevant": ["photos/swimming_turtle.jpg"]},
    {"query": "modern glass skyscraper building", "relevant": ["photos/modern_skyscraper.jpg", "photos/futuristic_building.jpg"]},
    {"query": "autumn leaves yellow orange trees", "relevant": ["photos/autumn_leaves.jpg"]},
    {"query": "lavender field purple flowers", "relevant": ["photos/lavender_field.jpg"]},
    {"query": "motorcycle riding on highway road", "relevant": ["photos/motorcycle_on_highway.jpg"]},
    {"query": "gourmet burger and fries", "relevant": ["photos/gourmet_burger.jpg"]}
]

# Verify all expected paths exist in paths set
valid_queries = []
for q in eval_queries:
    rel = [p for p in q["relevant"] if p in paths]
    if rel:
        valid_queries.append({"query": q["query"], "relevant": rel})
    else:
        print("Missing from active images:", q["relevant"])

print(f"Verified {len(valid_queries)} / {len(eval_queries)} queries")

with open(OUTPUT, "w", encoding="utf-8") as f:
    json.dump(valid_queries, f, indent=2)

print(f"Saved to {OUTPUT}")
