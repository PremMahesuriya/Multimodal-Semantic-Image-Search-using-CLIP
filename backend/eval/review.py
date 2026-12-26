"""Builds a page for checking the answers in eval/queries.json by eye.

Run from the backend folder:
    python -m eval.review

Open data/eval_review.html, click a photo to change its answer, then use "Download queries.json"
and put the downloaded file in backend/eval/. The page shows photos from your library, so it is
written to the data folder, which git ignores.
"""
import base64
import io
import json
from pathlib import Path

from PIL import Image

from app.config import settings
from app.db import get_connection
from eval.run_eval import QUERIES_FILE

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Check the benchmark answers</title>
<meta name="viewport" content="width=device-width">
<style>
body{font:15px/1.5 system-ui,sans-serif;margin:0;background:#f5f6f7;color:#1c2126}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #d5d9dd;padding:12px 24px;display:flex;gap:16px;align-items:center;flex-wrap:wrap;z-index:1}
h1{font-size:17px;margin:0}header p{margin:0;flex:1 1 320px;color:#4c555e}
button{font:inherit;cursor:pointer}header button{padding:7px 14px;border:1px solid #9aa3ab;border-radius:6px;background:#fff}
header button.main{background:#17653f;border-color:#17653f;color:#fff}
main{padding:8px 24px 48px}h2{font-size:18px;margin:28px 0 10px}h2 small{font-weight:400;color:#4c555e}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px}
.item{background:#fff;border:3px solid #c3c9ce;border-radius:8px;overflow:hidden;display:flex;flex-direction:column}
.item button{border:0;padding:0;background:#e9ebed;display:block;width:100%}
.item button:focus-visible{outline:3px solid #1f5fbf;outline-offset:-3px}
.item img{width:100%;height:130px;object-fit:contain;display:block}
.item div{display:flex;justify-content:space-between;padding:4px 8px;font-size:13px}
.item.yes{border-color:#1f8a56}.item.yes b{color:#17653f}.item.no img{opacity:.6}.item b{font-weight:600;color:#6a3434}
</style>
<header><h1>Check the benchmark answers</h1><p id="status" aria-live="polite"></p>
<button id="reset">Undo all changes</button><button id="save" class="main">Download queries.json</button></header>
<main id="main"></main>
<script>
const original = __DATA__, images = __IMAGES__, KEY = 'clipsearch-eval-review';
const signature = JSON.stringify(original);
let saved = null;
try { saved = JSON.parse(localStorage.getItem(KEY)); } catch {}
let changes = saved && saved.signature === signature ? saved.changes : {};
const id = (q, p) => q + '\\n' + p;
const isCorrect = (item, p) => item.relevant.includes(p) !== Boolean(changes[id(item.query, p)]);
function status() {
  const n = Object.keys(changes).length;
  document.getElementById('status').textContent = 'Green photos count as correct. Click a photo to change its answer. ' + (n ? n + ' changed.' : 'No changes yet.');
  try { localStorage.setItem(KEY, JSON.stringify({ signature, changes })); } catch {}
}
function paint(card, item, p) {
  const yes = isCorrect(item, p);
  card.className = 'item ' + (yes ? 'yes' : 'no');
  card.querySelector('b').textContent = yes ? 'Correct' : 'Wrong';
  card.querySelector('button').setAttribute('aria-pressed', yes);
}
function draw() {
  const main = document.getElementById('main'); main.replaceChildren();
  for (const item of original) {
    const title = document.createElement('h2'); title.textContent = item.query + ' ';
    const count = document.createElement('small'); title.append(count);
    const recount = () => { count.textContent = '(' + all.filter(p => isCorrect(item, p)).length + ' correct of ' + all.length + ')'; };
    const grid = document.createElement('div'); grid.className = 'grid';
    const all = [...item.relevant, ...(item.not_relevant || [])];
    for (const p of all) {
      const card = document.createElement('div'), button = document.createElement('button'), img = document.createElement('img');
      img.loading = 'lazy'; img.alt = p; img.src = images[p] ? images[p].thumb : ''; button.append(img);
      const row = document.createElement('div'), link = document.createElement('a');
      link.textContent = 'Full size'; link.target = '_blank'; link.href = images[p] ? images[p].full : '#';
      row.append(document.createElement('b'), link); card.append(button, row);
      button.onclick = () => { const k = id(item.query, p); if (changes[k]) delete changes[k]; else changes[k] = true; paint(card, item, p); recount(); status(); };
      paint(card, item, p); grid.append(card);
    }
    recount(); main.append(title, grid);
  }
  status();
}
document.getElementById('reset').onclick = () => { if (confirm('Undo all your changes?')) { changes = {}; draw(); } };
document.getElementById('save').onclick = () => {
  const result = original.map(item => {
    const all = [...item.relevant, ...(item.not_relevant || [])].sort();
    return { ...item, relevant: all.filter(p => isCorrect(item, p)), not_relevant: all.filter(p => !isCorrect(item, p)) };
  });
  const empty = result.filter(item => !item.relevant.length).map(item => item.query);
  if (empty.length) { alert('These searches have no correct photo, so they cannot be scored: ' + empty.join(', ')); return; }
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([JSON.stringify(result, null, 2) + '\\n'], { type: 'application/json' }));
  link.download = 'queries.json'; link.click();
};
draw();
</script></html>
"""


def script_json(value: object) -> str:
    """JSON that is safe inside a <script> element, whatever the file names contain."""
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")


def thumbnail(path: Path) -> str:
    """A small copy stored inside the page: some browsers don't let a local page load other local files."""
    if not path.exists():
        return ""
    with Image.open(path) as image:
        small = image.convert("RGB")
    small.thumbnail((240, 200))
    buffer = io.BytesIO()
    small.save(buffer, "JPEG", quality=70)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode()


def main() -> None:
    queries = json.loads(QUERIES_FILE.read_text(encoding="utf-8"))
    conn = get_connection(settings.db_path)
    ids = {row["path"]: row["id"] for row in conn.execute("SELECT id, path FROM images")}
    paths = {path for item in queries for path in item["relevant"] + item.get("not_relevant", [])}
    images = {
        path: {
            "thumb": thumbnail(settings.thumbs_dir / f"{ids[path]}.jpg"),
            "full": (settings.LIBRARY_DIR / path).resolve().as_uri(),
        }
        for path in paths
        if path in ids
    }
    target = settings.DATA_DIR / "eval_review.html"
    target.write_text(
        PAGE.replace("__DATA__", script_json(queries)).replace("__IMAGES__", script_json(images)), encoding="utf-8"
    )
    print(f"{len(queries)} searches and {len(paths)} photos to check. Open {target.resolve()}")
    if len(images) < len(paths):
        print(f"{len(paths) - len(images)} photos are no longer in the library.")


if __name__ == "__main__":
    main()
