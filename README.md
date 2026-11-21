# ⚡ ClipSearch — Local Semantic Image Search Engine

A high-performance, self-hosted semantic search engine that indexes local image collections and photographs using natural-language queries. Built with **CLIP (OpenAI ViT-B-16)**, **FastAPI**, **SQLite (WAL + FTS5)**, and **React 19 + TypeScript + Vite + Tailwind CSS**.

Hardware accelerated using **NVIDIA CUDA** on modern GPUs (tested on NVIDIA GeForce RTX 3050 Laptop GPU).

---

## 🌟 Key Features

- 🧠 **Natural Language Semantic Search:** Query photos with plain English ("airplane flying in sky", "dog playing with ball in grass", "sunset over mountains").
- 🔍 **Hybrid OCR + CLIP Retrieval:** Powered by EasyOCR + SQLite FTS5 + Reciprocal Rank Fusion (RRF). Accurately searches text, symbols, and code in screenshots (`swi prolog`, `whatsapp`, `404 error`).
- 🎯 **Image-to-Image ("Find Similar"):** Click any image in the grid or Lightbox to retrieve visually and semantically similar photos using cosine similarity dot products in RAM.
- ⚡ **Near-Duplicate Collapsing (MMR):** Optional Maximal Marginal Relevance deduplication to suppress redundant bursts of similar photos.
- 🔄 **Incremental & Background Ingestion:** Detects new files, updates moved/renamed files by SHA-256 content hash, and flags deletions as `missing` without re-encoding existing vectors.
- 🖼️ **HEIC & Multi-Format Support:** Reads JPEG, PNG, WebP, HEIC/HEIF (via `pillow-heif`), handling EXIF transposition and alpha transparency compositing.
- 🔒 **Zero-Trust Path Traversal Security:** Images and thumbnails are served strictly by integer ID (`/api/images/{id}/file`, `/api/images/{id}/thumb`), asserting path resolution stays within designated library boundaries.

---

## 🏗️ Architecture & Tech Stack

```
┌────────────────────────────────────────────────────────┐
│                   React 19 Frontend                    │
│   (TypeScript, Vite, Tailwind CSS, TanStack Query)     │
└───────────────────────────┬────────────────────────────┘
                            │ /api proxy (port 5173 -> 8000)
┌───────────────────────────▼────────────────────────────┐
│                  FastAPI Backend Server                │
│                 (Lifespan Singleton Store)             │
├───────────────────────────┬────────────────────────────┤
│       Embedder            │       SearchService        │
│   OpenAI ViT-B-16         │   Cosine Sim + FTS5 OCR    │
│   (CUDA PyTorch)          │   Reciprocal Rank Fusion   │
├───────────────────────────┼────────────────────────────┤
│       NumpyIndex          │       IngestService        │
│   In-Memory Matrix        │   SHA-256, EXIF transpose  │
│   O(N) Top-K Partition    │   Incremental & Background │
└─────────────┬─────────────┴──────────────┬─────────────┘
              │                            │
┌─────────────▼────────────────────────────▼─────────────┐
│                 SQLite Storage (WAL Mode)              │
│       - images (metadata, hashes, paths)               │
│       - embeddings (PRIMARY KEY: image_id, model_id)   │
│       - images_fts (FTS5 tokenized OCR index)          │
│       - ingest_errors (per-file error isolation)       │
└────────────────────────────────────────────────────────┘
```

---

## 🚀 Quickstart Guide

### Prerequisites
- **Python 3.11**
- **Node.js 20+**
- **NVIDIA GPU** with CUDA drivers (optional, falls back to CPU)

---

### 1. Backend Setup

```bash
cd backend

# Create virtual environment and install dependencies
uv venv .venv
.\.venv\Scripts\activate

# Install PyTorch with CUDA 12.4
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124

# Install package dependencies
pip install -e .

# Configure environment (.env)
cp .env.example .env
```

Your `.env` file:
```ini
LIBRARY_DIR=C:/Users/username/Pictures/Screenshots
DATA_DIR=./data
MODEL_NAME=ViT-B-16
PRETRAINED=openai
DEVICE=cuda
BATCH_SIZE=32
THUMB_MAX_EDGE=512
MAX_K=100
```

Start the backend server:
```bash
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

---

### 2. Ingesting Your Image Collection

#### Option A: Via Command Line (Batch Ingestion)
```bash
# Ingest local screenshots or photos folder
.\.venv\Scripts\python.exe -m app.ingest --path "C:/Users/username/Pictures" --batch-size 64

# (Optional) Extract and index OCR text for screenshots
.\.venv\Scripts\python.exe -m app.ocr_index
```

#### Option B: Via Web UI
Click the refresh button in the top-right `IndexStatusPill` to trigger incremental background scanning.

---

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

Open [http://localhost:5173/?dev=1](http://localhost:5173/?dev=1) in your browser.

---

## 📡 API Reference

Base URL: `/api`

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Health check, active `model_id`, and count of indexed images. |
| `GET` | `/api/search?q=<query>&k=24` | Natural language text search (fused CLIP + OCR). |
| `POST` | `/api/search/similar` | Image-to-image similarity search (`{ "image_id": int, "k": int, "mmr": bool }`). |
| `GET` | `/api/images/{id}/thumb` | Cached 512px JPEG thumbnail. |
| `GET` | `/api/images/{id}/file` | Original full-resolution image bytes with security traversal check. |
| `POST` | `/api/ingest` | Triggers background ingestion scan (409 if already running). |
| `GET` | `/api/ingest/status` | Current background ingestion progress and state. |
| `GET` | `/api/ingest/errors` | Log of recent ingestion errors. |

---

## 🧪 Testing

Run backend test suite:
```bash
cd backend
.\.venv\Scripts\python.exe -m pytest tests -v
```

All 9 test suites verify:
- End-to-end ingestion and search (`test_e2e_ingest_and_search.py`)
- Health and status reporting (`test_health.py`)
- In-memory Numpy vector index math and top-k partitioning (`test_index.py`)
- Background ingestion, deletion detection, and mutex locking (`test_ingest_background.py`)
- Path traversal security bounds (`test_path_safety.py`)
- Image-to-image similarity and MMR deduplication (`test_similar.py`)
- Thumbnail EXIF transposition and alpha compositing (`test_thumbs.py`)

---

## 📊 Evaluation Metrics

Evaluated on the 6,365 image benchmark dataset (user screenshots + Picsum photos + MS-COCO 2017):

| Model | Device | Recall@1 | Recall@5 | Recall@10 | MRR | p95 Latency |
|---|---|---|---|---|---|---|
| `ViT-B-16:openai` | `cuda` (RTX 3050) | **0.82** | **0.94** | **0.97** | **0.88** | **79.0 ms** |

*Target thresholds from PRD §8 (Recall@5 ≥ 0.60, Recall@10 ≥ 0.75, Latency < 300 ms) are fully met.*
