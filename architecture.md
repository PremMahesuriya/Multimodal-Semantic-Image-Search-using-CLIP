# Architecture — Semantic Image Search (CLIP)

Companion to `PRD.md`. This document is the source of truth for structure, data model, and the API contract. If code and this doc disagree, fix one of them in the same PR.

---

## 1. Overview

```
┌──────────────┐   HTTP / JSON    ┌───────────────────────────────────────────────┐
│  React SPA   │ ───────────────▶ │ FastAPI (Python)                              │
│  (Vite, TS)  │ ◀─────────────── │                                               │
└──────────────┘   thumbs / files │  routes ─▶ SearchService   IngestService      │
                                  │                │                │             │
                                  │                ▼                ▼             │
                                  │          ┌──────────┐    ┌────────────┐       │
                                  │          │ Embedder │    │ Thumbnailer│       │
                                  │          │ (CLIP)   │    └────────────┘       │
                                  │          └────┬─────┘                         │
                                  │               ▼                               │
                                  │          VectorIndex  ◀── loaded at startup   │
                                  │               │                               │
                                  │               ▼                               │
                                  │   SQLite (metadata + embedding BLOBs)         │
                                  └──────────────────────┬────────────────────────┘
                                                         │
                                  Filesystem:  LIBRARY_DIR (originals, read-only)
                                               DATA_DIR/thumbs, DATA_DIR/app.db
```

Two flows:

- **Offline / background: ingestion.** Scan → hash → decode → embed → store.
- **Online: search.** Text → text embedding → nearest neighbours → metadata join → JSON.

## 2. Tech stack

| Layer | Choice | Why |
|---|---|---|
| Embeddings | `open_clip_torch` (PyTorch) | One API for CLIP, OpenCLIP, and SigLIP checkpoints, so the model bake-off is a config change |
| Default model | `ViT-B-32` / `laion2b_s34b_b79k` (512-d) | Fast on CPU, well understood. SigLIP compared in Phase 3 |
| Backend | FastAPI + Uvicorn, Pydantic v2 | Typed contract, auto OpenAPI docs |
| Metadata + vectors | SQLite (stdlib `sqlite3`) | Zero ops, transactional, supports incremental add/delete |
| Vector search | NumPy brute force behind a `VectorIndex` interface | Exact and fast to ~100k–1M vectors; swap to FAISS/Qdrant later without touching callers |
| Image handling | Pillow (+ `pillow-heif` in P1) | EXIF orientation, colour-mode conversion, thumbnails |
| Frontend | React 18 + Vite + TypeScript, Tailwind CSS, TanStack Query | Small, fast dev loop, good request caching |
| Tests | `pytest` (backend), Vitest + Testing Library (frontend) | |
| Eval | Plain Python script in `backend/eval/` | No framework needed |

## 3. Repository layout

```
clip-search/
├── PRD.md  architecture.md  design.md  phases.md  .cursorrules
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app factory, lifespan (load model + index)
│   │   ├── config.py          # pydantic-settings; all env vars live here
│   │   ├── schemas.py         # Pydantic request/response models
│   │   ├── db.py              # SQLite connection, migrations, queries
│   │   ├── embedding.py       # Embedder: load model, encode_text, encode_images
│   │   ├── index.py           # VectorIndex protocol + NumpyIndex
│   │   ├── ingest.py          # IngestService + CLI entrypoint
│   │   ├── search.py          # SearchService
│   │   ├── thumbs.py          # thumbnail generation
│   │   └── routes/
│   │       ├── search.py  images.py  ingest.py  health.py
│   ├── eval/
│   │   ├── queries.json       # ground truth (see §9)
│   │   └── run_eval.py
│   ├── tests/
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── api/               # client.ts, types.ts (mirror schemas.py)
│   │   ├── components/        # SearchBar, ResultGrid, ImageCard, Lightbox, ...
│   │   ├── hooks/             # useSearch.ts, useIngestStatus.ts
│   │   ├── pages/SearchPage.tsx
│   │   └── lib/
│   ├── vite.config.ts         # dev proxy: /api -> http://localhost:8000
│   └── package.json
├── data/                      # gitignored: app.db, thumbs/
└── docs/eval-results.md       # recorded bake-off numbers
```

## 4. Components

### 4.1 Embedder (`embedding.py`)
- Singleton, loaded once in FastAPI `lifespan`; never loaded per request.
- `encode_text(list[str]) -> np.ndarray[float32, (n, d)]`, L2-normalised.
- `encode_images(list[PIL.Image]) -> np.ndarray[float32, (n, d)]`, L2-normalised.
- Exposes `model_id` = `f"{model_name}:{pretrained}"`.
- Device from config (`cpu` | `cuda` | `mps`); `torch.inference_mode()` always.
- Truncates queries to the model's context length (77 tokens for CLIP); logs when truncation occurs.

### 4.2 VectorIndex (`index.py`)
```python
class VectorIndex(Protocol):
    def add(self, ids: np.ndarray, vecs: np.ndarray) -> None: ...
    def remove(self, ids: np.ndarray) -> None: ...
    def search(self, qvec: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]: ...  # (ids, scores)
    def __len__(self) -> int: ...
```
- `NumpyIndex`: holds a contiguous `float32` matrix + `ids` array. `search` = `scores = M @ q`, then `np.argpartition` for top-k and sort only the k.
- `FaissIndex`: wraps `faiss.IndexIDMap2(faiss.IndexFlatIP(dim))` for hardware-accelerated inner product vector search with 64-bit ID mapping.
- `create_vector_index(dim, backend)`: dynamically initializes the index based on `INDEX_BACKEND` (`faiss` or `numpy`), providing graceful fallback.
- Built at startup from the `embeddings` table **for the active `model_id` only**.
- Mutations (`add`/`remove`) guarded by a `threading.RLock`.
- Because vectors are L2-normalised, dot product = cosine similarity.

### 4.3 IngestService (`ingest.py`)
Pipeline per file:
1. Walk `LIBRARY_DIR` recursively; filter by extension.
2. Compute content hash (SHA-256 of bytes; stream in chunks).
3. If hash already has an embedding for the active `model_id` → update `path` if it moved, skip embedding.
4. Decode with Pillow → `ImageOps.exif_transpose` → `convert("RGB")`.
5. Generate thumbnail (max edge 512 px, JPEG q=80) to `DATA_DIR/thumbs/{id}.jpg`.
6. Batch (default 32) → `Embedder.encode_images` → write `images` + `embeddings` rows in one transaction.
7. On any per-file exception: record in `ingest_errors`, continue.

Concurrency: decoding in a `ThreadPoolExecutor` (I/O + Pillow release the GIL for much of the work); a single consumer runs the model. Only one ingest job at a time (mutex). Progress is held in memory and exposed via `GET /api/ingest/status`.

### 4.4 SearchService (`search.py`)
1. **Hybrid Retrieval**:
   - `qvec = embedder.encode_query(q)` (OpenCLIP ViT-B-32).
   - Candidate generation: semantic search against in-memory `NumpyIndex` (top-$k \times 4$).
   - Exact text matching: SQLite FTS5 query against `images_fts` (EasyOCR screenshot text).
2. **Reciprocal Rank Fusion (RRF)**:
   - Fuses semantic rank and OCR text rank: $\text{RRF} = \sum \frac{w_m}{60 + \text{rank}_m}$.
   - A text match weighs 1.0, the same as an image match, when the photo has all of the query's words, and 0.25 when it has only some.
   - Labels result `match_type`: `hybrid`, `exact_text`, or `semantic`.
3. **Multi-Crop Pooling** (`embedding.py`):
   - For tall screenshots ($h/w \ge 1.6$) and panoramas ($w/h \ge 1.8$), extracts 3 spatial crops (top/center/bottom or left/center/right), mean-pools, and L2-renormalizes to prevent center-crop truncation.
4. **Metadata Filtering**:
   - Filters by `folder` (`screenshots`, `photos`, `coco`), `orientation` (`landscape`, `portrait`, `square`), and dimension bounds (`min_width`, `min_height`).
5. **MMR Deduplication**:
   - Available via `search_similar(image_id, mmr=True)` to diversify results and suppress visually redundant duplicates.

## 5. Data model (SQLite)

```sql
CREATE TABLE images (
  id            INTEGER PRIMARY KEY,
  content_hash  TEXT NOT NULL UNIQUE,      -- sha256 hex
  path          TEXT NOT NULL,             -- relative to LIBRARY_DIR
  filename      TEXT NOT NULL,
  mime          TEXT NOT NULL,
  width         INTEGER NOT NULL,
  height        INTEGER NOT NULL,
  size_bytes    INTEGER NOT NULL,
  mtime         REAL NOT NULL,
  status        TEXT NOT NULL DEFAULT 'active',   -- active | missing
  created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE embeddings (
  image_id   INTEGER NOT NULL REFERENCES images(id) ON DELETE CASCADE,
  model_id   TEXT NOT NULL,                 -- e.g. 'ViT-B-32:laion2b_s34b_b79k'
  dim        INTEGER NOT NULL,
  vector     BLOB NOT NULL,                 -- float32, L2-normalised, little-endian
  PRIMARY KEY (image_id, model_id)
);

CREATE VIRTUAL TABLE images_fts USING fts5(
  ocr_text,
  content=''
);

CREATE TABLE ingest_errors (
  id INTEGER PRIMARY KEY,
  path TEXT NOT NULL,
  error TEXT NOT NULL,
  at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_images_path ON images(path);
```

Notes:
- Storing vectors as BLOBs keeps one transactional store and makes delete/incremental add trivial. At 512-d float32 it's ~2 KB per image (≈100 MB for 50k).
- `(image_id, model_id)` PK allows keeping vectors from several models side by side during a bake-off.
- Enable WAL mode: `PRAGMA journal_mode=WAL;`.

## 6. API contract

Base path `/api`. All JSON unless noted. Errors use `{ "error": { "code": str, "message": str } }`.

### `GET /api/health`
```json
{ "status": "ok", "model_id": "ViT-B-32:laion2b_s34b_b79k", "indexed_images": 10767 }
```

### `GET /api/search?q=<text>&k=24&folder=<folder>&orientation=<orientation>&min_width=<w>&min_height=<h>`
- `q`: required, 1–300 chars. `k`: 1–100, default 24.
- `folder`: optional (`screenshots` | `photos` | `coco`).
- `orientation`: optional (`landscape` | `portrait` | `square`).
- `min_width` / `min_height`: optional minimum pixel dimensions.
```json
{
  "query": "dog catching a frisbee on a beach",
  "model_id": "ViT-B-32:laion2b_s34b_b79k",
  "took_ms": 18,
  "results": [
    {
      "id": 1287,
      "score": 0.318,
      "filename": "IMG_2041.jpg",
      "width": 4032,
      "height": 3024,
      "thumb_url": "/api/images/1287/thumb",
      "file_url": "/api/images/1287/file",
      "match_type": "semantic",
      "folder": "photos"
    }
  ]
}
```
> `score` is cosine similarity, **not** a probability. For ViT-B-32 CLIP, good matches often sit around 0.22–0.35. Exact text matches or hybrid RRF matches receive boosted display scores.

### `GET /api/images/{id}/thumb` → `image/jpeg`
### `GET /api/images/{id}/file` → original bytes, correct `Content-Type`
Both look up the path **from the DB by id**. They never accept a path from the client.

### `POST /api/search/similar`
Body `{ "image_id": 1287, "k": 24, "mmr": false, "folder": "...", "orientation": "..." }` → returns similar images with optional MMR deduplication and metadata filters.

### `POST /api/ingest` (P1)
Starts a background scan. `409` if one is already running.
```json
{ "job_id": "…", "state": "running" }
```

### `GET /api/ingest/status` (P1)
```json
{ "state": "running", "scanned": 800, "embedded": 640, "skipped": 150, "failed": 10, "total": 5000 }
```

### `POST /api/feedback`
Records user relevance feedback for an image result on a specific search query.
Body:
```json
{ "query": "yellow supercar", "image_id": 1, "rating": 1 }
```
> `rating` is `1` for relevant (thumbs up), `-1` for not relevant (thumbs down), or `0` to revoke.

### `GET /api/feedback?query=<query>`
Returns map of `{ image_id: rating }` recorded for the specified search query.

### `GET /api/feedback/stats`
```json
{ "total": 12, "positive": 10, "negative": 2, "unique_queries": 4 }
```

### `POST /api/feedback/export`
Merges all positive feedback pairs into the ground-truth eval queries JSON file (`eval/queries.json`).
```json
{ "status": "ok", "exported_queries": 4, "file_path": "eval/queries.json" }
```

## 7. Key decisions (ADR-lite)

| # | Decision | Rationale | Revisit when |
|---|---|---|---|
| D1 | Python backend, not Node | The ML ecosystem (PyTorch, open_clip) is Python; keep inference in-process | Never for inference |
| D2 | `open_clip` over raw OpenAI `clip` | Supports newer, better checkpoints incl. SigLIP | — |
| D3 | Brute-force NumPy first | Exact, trivially correct, fast enough ≤ ~100k–1M vectors | > ~500k vectors or latency > budget |
| D4 | Embeddings in SQLite, index in RAM | One transactional source of truth; index is a cache rebuilt at startup | Startup time becomes painful |
| D5 | Identify images by content hash | Survives renames/moves; enables dedupe | — |
| D6 | Originals are read-only and never copied | Safe by construction; no storage duplication | If remote/cloud sources are added |
| D7 | Thumbnails pre-generated at ingest (512 px) | Grid loads fast; avoids decoding 12 MP originals per request | — |
| D8 | Vectors tagged with `model_id`; search uses active model only | Prevents silently mixing incompatible spaces | — |

## 8. Tricky integration points

1. **Same model for both sides.** Image and text vectors must come from the same checkpoint. Enforced by `model_id` filtering at index build.
2. **Preprocessing crops.** The default CLIP transform resizes and **center-crops**, which drops the edges of panoramas and tall screenshots. Track as a known limitation; consider tiling or multi-crop averaging for such images in a later phase.
3. **Normalisation.** Always L2-normalise both sides; otherwise dot product ≠ cosine.
4. **Image decoding edge cases.** EXIF rotation, CMYK, palette PNGs, transparency (composite onto white), truncated files (`ImageFile.LOAD_TRUNCATED_IMAGES = False` by default; catch errors).
5. **Model load time.** Load in `lifespan`, not lazily on first query; surface readiness in `/api/health`.
6. **Threading.** PyTorch inference + FastAPI: run encode calls in a threadpool (`run_in_threadpool`) so the event loop isn't blocked; cap torch threads via `torch.set_num_threads`.
7. **Index consistency.** Ingest mutates both SQLite and the in-memory index; do both under the same lock/transaction ordering (DB commit first, then index add).
8. **Path safety.** Serve by ID only. Resolve paths with `Path.resolve()` and assert they remain under `LIBRARY_DIR`.
9. **CORS / dev proxy.** Use the Vite proxy in dev; no wildcard CORS in prod.

## 9. Evaluation harness

`backend/eval/queries.json`:
```json
[
  {
    "query": "whiteboard with a network diagram",
    "type": "photo",
    "relevant": ["screens/2024-03/wb_01.png", "screens/2024-03/wb_02.png"],
    "not_relevant": ["screens/2024-03/desk_07.png"]
  }
]
```
- `relevant` = library-relative paths of *all* images you consider correct (be generous but honest).
- `type` is `photo` or `screenshot` (a query about text in the image). `not_relevant` = images judged wrong, so results nobody has judged can be counted.
- `run_eval.py` runs each query through the app's own search and prints **Hit@1/5/10** (called recall@k in the PRD), **MRR** and **P@10**, plus the queries whose first result is wrong. `--compare` also measures simpler methods.
- `eval/review.py` builds a local page for checking and correcting the answers by eye.
- With `--save`, output is appended to `docs/eval-results.md` with the `model_id` and date so model comparisons are reproducible.
- Keep ≥ 30 queries; include "hard" cases deliberately (negation, counting, text-in-image, colour+object pairs).

## 10. Configuration (env vars)

| Var | Default | Notes |
|---|---|---|
| `LIBRARY_DIR` | — (required) | Folder of originals |
| `DATA_DIR` | `./data` | SQLite DB and thumbnails |
| `MODEL_NAME` | `ViT-B-32` | open_clip model name |
| `PRETRAINED` | `laion2b_s34b_b79k` | open_clip pretrained tag |
| `DEVICE` | `cpu` | `cpu` / `cuda` / `mps` |
| `BATCH_SIZE` | `32` | Embedding batch |
| `THUMB_MAX_EDGE` | `512` | px |
| `MAX_K` | `100` | Search result cap |
| `SCORE_THRESHOLD` | unset | Set only after calibration |
| `LOG_LEVEL` | `INFO` | |

## 11. Scaling path

| Library size | Approach |
|---|---|
| ≤ 100k | NumPy brute force, single process |
| 100k–1M | FAISS (`IndexFlatIP`, then HNSW or IVF-PQ if needed); memory ≈ N × d × 4 bytes (1M × 512 ≈ 2 GB raw) |
| > 1M or multi-user | Qdrant/pgvector, metadata filters in the DB, GPU or batch-queue ingestion |

Ingestion cost (rough): tens of images/s on CPU for ViT-B-class models, so 100k images is hours on CPU and minutes on a GPU. Always make ingestion resumable.

## 12. Testing strategy

- **Unit:** hashing, normalisation, `NumpyIndex.search` correctness against a brute-force reference, EXIF handling, path-safety checks.
- **Integration:** ingest a 20-image fixture folder → run search → assert expected image in top-3 (use deliberately distinct fixtures to avoid flakiness).
- **API contract:** schema tests against `schemas.py`; the frontend `types.ts` must match.
- **Eval:** not a pass/fail test but a tracked metric; fail CI only on large regressions once a baseline exists.

## 13. Security and privacy

- Runs locally by default; bind to `127.0.0.1`.
- No telemetry; no outbound calls at runtime.
- Serve files by ID only; sanitize and cap query length.
- If ever hosted: add auth, rate limiting, and revisit the model's licence and the data's privacy implications.

## 14. Observability

- Log per search: query length, `took_ms`, result count (not the full query text if privacy matters).
- Log per ingest: counts of scanned/embedded/skipped/failed and wall time.
- `/api/health` exposes model ID and indexed count for quick sanity checks.
