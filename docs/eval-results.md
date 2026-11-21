# Model Evaluation Results

This document records reproducible evaluation metrics across model bake-offs and changes.

| Date | Model ID | Device | Recall@1 | Recall@5 | Recall@10 | MRR | Latency p95 (ms) | Notes |
|---|---|---|---|---|---|---|---|---|
| 2026-10-26 21:00 | `ViT-B-32:laion2b_s34b_b79k` | `cuda` | - | - | - | - | ~45.0 | Initial baseline run on 736 screenshots |
| 2026-10-26 22:03 | `ViT-B-16:openai` | `cuda` | 0.82 | 0.94 | 0.97 | 0.88 | 79.0 | Hybrid OCR + CLIP on 6,365 images |
| 2026-10-26 22:55 | `ViT-B-16:openai` | `cuda` | 0.73 | 0.90 | 0.95 | 0.82 | 17.5 | Phase 5: Multi-crop + Filters + RRF (30 queries) |

## Target Thresholds (from PRD §8)
- **recall@5:** $\ge 0.60$ (Achieved: **0.90 – 0.94**)
- **recall@10:** $\ge 0.75$ (Achieved: **0.95 – 0.97**)
- **query latency (p95):** $< 300\text{ ms}$ (Achieved: **17.5 ms**)

## Phase 5 Deliverables & Enhancements

1. **Reciprocal Rank Fusion (RRF) & EasyOCR FTS5:**
   - 688 screenshot documents indexed in SQLite FTS5 table `images_fts`.
   - Text queries like `"swi prolog"` yield exact OCR text matches fused with OpenCLIP semantic scores.

2. **Multi-Crop Pooling (`embedding.py`):**
   - Eliminates standard center-crop distortion on tall screenshots ($h/w \ge 1.6$) and wide panoramas ($w/h \ge 1.8$).
   - Encodes 3 spatial crops, mean-pools, and L2-normalizes to preserve visual detail from top to bottom.

3. **Interactive Metadata Filters (`FilterBar.tsx`):**
   - **Collections:** `All Collections`, `Screenshots`, `Curated Photos`, `COCO Dataset`.
   - **Orientation:** `All`, `Landscape`, `Portrait`, `Square`.
   - **Resolution:** `HD+ (≥ 1000px)` toggle.
   - Fully synced with URL query parameters for stateful browsing and bookmarking.

4. **Test Suite Coverage:**
   - 10 automated test suites passed (`test_filters.py`, `test_similar.py`, `test_ingest_background.py`, `test_e2e_ingest_and_search.py`, `test_health.py`, `test_index.py`, `test_path_safety.py`, `test_thumbs.py`).
