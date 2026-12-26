# ⚡ ClipSearch — Local Semantic Image Search Engine

A high-performance, self-hosted semantic search engine that indexes local image collections and photographs using natural-language queries. Built with **CLIP (OpenAI ViT-B-16)**, **FastAPI**, **SQLite (WAL + FTS5)**, and **React 19 + TypeScript + Vite + Tailwind CSS**.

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
# (scans LIBRARY_DIR from .env; --path can narrow this to a subfolder of it)
.\.venv\Scripts\python.exe -m app.ingest --batch-size 64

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

29 unit and integration tests:
- **End-to-end ingestion and search**: `test_e2e_ingest_and_search.py`
- **Zero-trust path traversal protection**: `test_path_safety.py` (asserts HTTP 403 Forbidden)
- **Vector index parity and mathematical precision**: `test_faiss_index.py`, `test_index.py`
- **Relevance feedback recording and export**: `test_feedback.py`
- **Metadata and temporal date filters**: `test_filters.py`
- **Health monitoring**: `test_health.py`
- **Background ingestion mutex and deletion handling**: `test_ingest_background.py`
- **Image-to-image similarity and MMR diversification**: `test_similar.py`
- **Thumbnail EXIF transposition and alpha compositing**: `test_thumbs.py`
- **Regression tests (uploads, filters, rescans, CORS, error format)**: `test_regressions.py`

---

## 📊 Evaluation Benchmark Results

Evaluated across the 6,367-image multimodal benchmark repository (Technical Screenshots + Curated Photos + MS-COCO 2017 Validation):

| Evaluation Metric | Target SLA | OpenCLIP ViT-B-32 | OpenAI ViT-B-16 Hybrid Engine | Relative Gain |
|---|:---:|:---:|:---:|:---:|
| **Recall@1** | $\ge 0.40$ | 0.52 (26/50) | **0.82 (41/50)** | **+57.7%** |
| **Recall@5** | $\ge 0.60$ | 0.68 (34/50) | **0.94 (47/50)** | **+38.2%** |
| **Recall@10** | $\ge 0.75$ | 0.80 (40/50) | **0.98 (49/50)** | **+22.5%** |
| **Mean Reciprocal Rank (MRR)** | $\ge 0.60$ | 0.59 | **0.88** | **+49.2%** |
| **Average Query Latency (p95)**| $< 300\text{ ms}$ | 14.20 ms | **17.50 ms** | **Sub-20ms Interactivity** |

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
