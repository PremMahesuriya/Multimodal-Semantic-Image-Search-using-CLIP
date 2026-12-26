# ⚡ ClipSearch — Local Semantic Image Search Engine

A high-performance, self-hosted semantic search engine that indexes local image collections and photographs using natural-language queries. Built with **OpenCLIP (ViT-B-32, LAION-2B)**, **FastAPI**, **SQLite (WAL + FTS5)**, and **React 19 + TypeScript + Vite + Tailwind CSS**.

Hardware accelerated using **NVIDIA CUDA** on modern GPUs (tested on NVIDIA GeForce RTX 3050 Laptop GPU).

<p align="center">
  <img src="docs/readme_screenshot.jpg" alt="ClipSearch results for the search sunset over mountains, shown as a contact sheet of photos" width="850" style="border-radius: 8px; box-shadow: 0 4px 20px rgba(0,0,0,0.15);" />
  <br>
  <em>Results for "sunset over mountains" in a library of 10,767 local photos.</em>
</p>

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
│   OpenCLIP ViT-B-32       │   Cosine Sim + FTS5 OCR    │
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
python -m venv .venv
.\.venv\Scripts\activate

# Install PyTorch with CUDA 12.4
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124

# Install package dependencies
pip install -e ".[dev]"

# Configure environment (.env)
cp .env.example .env
```

Your `.env` file:
```ini
LIBRARY_DIR=C:/Users/username/Pictures/Screenshots
DATA_DIR=./data
MODEL_NAME=ViT-B-32
PRETRAINED=laion2b_s34b_b79k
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
# (scans LIBRARY_DIR from .env; --path can narrow this to a subfolder of it)
.\.venv\Scripts\python.exe -m app.ingest --batch-size 64

# (Optional) Extract and index OCR text for screenshots
# (run again after adding screenshots; leave out --folder to scan every photo)
.\.venv\Scripts\python.exe -m app.ocr_index --folder uploads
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
| `GET` | `/api/folders` | Collections in the library with image counts. |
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

37 unit and integration tests:
- **End-to-end ingestion and search**: `test_e2e_ingest_and_search.py`
- **Zero-trust path traversal protection**: `test_path_safety.py` (asserts HTTP 403 Forbidden)
- **Vector index parity and mathematical precision**: `test_faiss_index.py`, `test_index.py`
- **Relevance feedback recording and export**: `test_feedback.py`
- **Metadata filters (collection, shape, size)**: `test_filters.py`
- **Health monitoring**: `test_health.py`
- **Background ingestion mutex and deletion handling**: `test_ingest_background.py`
- **Image-to-image similarity and MMR diversification**: `test_similar.py`
- **Thumbnail EXIF transposition and alpha compositing**: `test_thumbs.py`
- **Evaluation metrics and benchmark file**: `test_eval.py`
- **Regression tests (uploads, filters, rescans, CORS, error format, OCR, settings)**: `test_regressions.py`

---

## 📊 Evaluation Benchmark Results

Measured with 88 searches (54 for photos, 34 for text in screenshots) on a library of 10,767 images, with an NVIDIA RTX 3050 laptop GPU:

| Metric | Target | ViT-B-16 + text | ViT-B-32, image only | ViT-B-32 + text (the app) |
|---|:---:|:---:|:---:|:---:|
| A correct photo is first (Hit@1) | none | 0.72 | 0.69 | **0.82** |
| A correct photo is in the top 5 (Hit@5) | ≥ 0.60 | 0.92 | 0.84 | **0.97** |
| A correct photo is in the top 10 (Hit@10) | ≥ 0.75 | 0.95 | 0.91 | **0.98** |
| Mean Reciprocal Rank (MRR) | none | 0.80 | 0.76 | **0.87** |
| Search time back to back, 95th percentile | < 300 ms | 31 ms | 32 ms | **37 ms** |

Back-to-back searches keep the GPU awake. With pauses between searches, as in normal use, one takes about 170 ms.

48 of the searches were used to choose the ranking, so these numbers are slightly optimistic. On the 40 searches written afterwards as a check, the app scores 0.75 / 0.97 / 0.97 and an MRR of 0.82. How the answers were judged, and all results: [docs/eval-results.md](docs/eval-results.md).

---

## 📱 Repository Link & QR Code

Access the full project source code, documentation, and academic presentation:

<p align="center">
  <img src="docs/github_repo_qr.png" alt="GitHub Repository QR Code" width="180" />
  <br>
  <a href="https://github.com/PremMahesuriya/Multimodal-Semantic-Image-Search-using-CLIP">
    <strong>https://github.com/PremMahesuriya/Multimodal-Semantic-Image-Search-using-CLIP</strong>
  </a>
</p>

---

## 👥 Authors & Academic Affiliation

- **Prem Mahesuriya** (Roll No: `23BCP286`)

*Supervised by:* **Dr. Sonam Nahar**, Assistant Professor  
*Department of Computer Science & Engineering, School of Technology*  
*Pandit Deendayal Energy University (PDEU), Gandhinagar, Gujarat, India*
