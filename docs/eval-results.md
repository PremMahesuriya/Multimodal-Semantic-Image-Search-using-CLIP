# Model Evaluation Results

Current results are under [Results on the rebuilt benchmark](#results-on-the-rebuilt-benchmark).

## Old results (do not use)

These runs used an earlier query set with wrong and missing answers, on a smaller library. They can't be compared with the current results.

| Date | Model ID | Device | Recall@1 | Recall@5 | Recall@10 | MRR | Latency p95 (ms) | Notes |
|---|---|---|---|---|---|---|---|---|
| 2026-10-26 21:00 | `ViT-B-32:laion2b_s34b_b79k` | `cuda` | - | - | - | - | ~45.0 | Initial baseline run on 736 screenshots |
| 2026-10-26 22:03 | `ViT-B-16:openai` | `cuda` | 0.82 | 0.94 | 0.97 | 0.88 | 79.0 | Hybrid OCR + CLIP on 6,365 images |
| 2026-10-26 22:55 | `ViT-B-16:openai` | `cuda` | 0.73 | 0.90 | 0.95 | 0.82 | 17.5 | Phase 5: Multi-crop + Filters + RRF (30 queries) |

## Target Thresholds (from PRD §8)
- **recall@5:** $\ge 0.60$ (measured now: **0.97**)
- **recall@10:** $\ge 0.75$ (measured now: **0.98**)
- **query latency (p95):** $< 300\text{ ms}$ (measured now: **about 37 ms** back to back, about 170 ms with pauses between searches, as in normal use)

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

## Results on the rebuilt benchmark

**Queries.** There are 88, in two sets, each written before its results were seen.

- *First set, 48 queries* (34 describe a photo, 14 name text in a screenshot). It started with 50; "a dog sitting on grass" and "youtube video" were left out because the library has no correct photo for them. This set was used to choose the model and the text weights.
- *Check set, 40 queries* (20 and 20). They were written before the search was changed and were not used to choose anything.

**Answers.** For each query, the top 10 results of several search methods were combined, shuffled and judged one by one as correct or wrong. The methods were image search with three models (with and without prompt variations), text search, and both together. A photo is correct only if it shows everything the query names. Claude made these judgments, using the recognized text for screenshots. They should be checked by a person with `python -m eval.review`.

**Metrics.** Hit@k is the share of queries with at least one correct photo in the first k results (the PRD calls this recall@k). MRR is the average of 1 / rank of the first correct photo. P@10 is the share of the first 10 results that are correct, or, for a query with fewer than 10 correct photos, the share of those that were found.

**Limits.** 88 queries is a small set, so small differences between methods are not reliable. Correct photos that none of the methods found are not counted.

Run it again from the `backend` folder with `python -m eval.run_eval --compare --save`.

### Search change of 2026-12-26

The model changed from `ViT-B-16:openai` to `ViT-B-32:laion2b_s34b_b79k`. A text match now counts as much as an image match when the photo has all of the query's words. Before, text-only matches for queries of three or more words counted a quarter, so exact matches did not reach the top 10.

| Set | Version | Hit@1 | Hit@5 | Hit@10 | MRR | P@10 |
|---|---|:---:|:---:|:---:|:---:|:---:|
| First set (48) | Before | 0.65 | 0.92 | 0.94 | 0.76 | 0.68 |
| First set (48) | After | 0.88 | 0.96 | 0.98 | 0.91 | 0.78 |
| Check set (40) | Before | 0.70 | 0.88 | 0.93 | 0.78 | 0.74 |
| Check set (40) | After | 0.75 | 0.97 | 0.97 | 0.82 | 0.88 |

The check set is the fairer measure. On it, the gain in P@10 is reliable (95% range +0.05 to +0.24). The gains in Hit@1 (-0.10 to +0.20) and MRR (-0.06 to +0.15) are too small to be sure of. With the new ranking, ViT-B-16 does about as well as ViT-B-32 on the check set for the first result (0.78 and 0.75) and worse for P@10 (0.79 and 0.88).

The first run below was made before the change, the second after it.

### 2026-12-26 22:52, 10,767 photos, cuda

**All queries (48)**

| Method | Hit@1 | Hit@5 | Hit@10 | MRR | P@10 |
|---|:---:|:---:|:---:|:---:|:---:|
| ViT-B-32, image only | 0.77 | 0.83 | 0.88 | 0.80 | 0.67 |
| ViT-B-32 + text | 0.83 | 0.92 | 0.94 | 0.87 | 0.73 |
| ViT-B-16, image only | 0.58 | 0.83 | 0.85 | 0.68 | 0.61 |
| ViT-B-16 + text (the app) | 0.65 | 0.92 | 0.94 | 0.76 | 0.68 |

**Photo queries (34)**

| Method | Hit@1 | Hit@5 | Hit@10 | MRR | P@10 |
|---|:---:|:---:|:---:|:---:|:---:|
| ViT-B-32, image only | 0.97 | 0.97 | 1.00 | 0.97 | 0.86 |
| ViT-B-32 + text | 0.88 | 0.97 | 1.00 | 0.93 | 0.84 |
| ViT-B-16, image only | 0.71 | 0.94 | 0.97 | 0.81 | 0.76 |
| ViT-B-16 + text (the app) | 0.65 | 0.94 | 0.97 | 0.78 | 0.74 |

**Screenshot text queries (14)**

| Method | Hit@1 | Hit@5 | Hit@10 | MRR | P@10 |
|---|:---:|:---:|:---:|:---:|:---:|
| ViT-B-32, image only | 0.29 | 0.50 | 0.57 | 0.36 | 0.21 |
| ViT-B-32 + text | 0.71 | 0.79 | 0.79 | 0.74 | 0.47 |
| ViT-B-16, image only | 0.29 | 0.57 | 0.57 | 0.39 | 0.25 |
| ViT-B-16 + text (the app) | 0.64 | 0.86 | 0.86 | 0.74 | 0.53 |

| Method | Hit@1, 95% range | MRR, 95% range | Median ms | p95 ms | Unjudged results |
|---|:---:|:---:|:---:|:---:|:---:|
| ViT-B-32, image only | 0.65 to 0.90 | 0.68 to 0.90 | 26.7 | 35.8 | 0 |
| ViT-B-32 + text | 0.73 to 0.92 | 0.78 to 0.95 | 27.7 | 31.7 | 0 |
| ViT-B-16, image only | 0.44 to 0.73 | 0.57 to 0.79 | 26.2 | 29.9 | 0 |
| ViT-B-16 + text (the app) | 0.52 to 0.77 | 0.67 to 0.85 | 28.0 | 34.7 | 0 |

### 2026-12-26 23:02, 10,767 photos, cuda

**All queries (88)**

| Method | Hit@1 | Hit@5 | Hit@10 | MRR | P@10 |
|---|:---:|:---:|:---:|:---:|:---:|
| ViT-B-16, image only | 0.64 | 0.83 | 0.85 | 0.71 | 0.63 |
| ViT-B-16 + text | 0.72 | 0.92 | 0.95 | 0.80 | 0.74 |
| ViT-B-32, image only | 0.69 | 0.84 | 0.91 | 0.76 | 0.72 |
| ViT-B-32 + text (the app) | 0.82 | 0.97 | 0.98 | 0.87 | 0.82 |

**Photo queries (54)**

| Method | Hit@1 | Hit@5 | Hit@10 | MRR | P@10 |
|---|:---:|:---:|:---:|:---:|:---:|
| ViT-B-16, image only | 0.78 | 0.96 | 0.98 | 0.86 | 0.77 |
| ViT-B-16 + text | 0.78 | 0.96 | 0.98 | 0.86 | 0.76 |
| ViT-B-32, image only | 0.91 | 0.98 | 1.00 | 0.94 | 0.85 |
| ViT-B-32 + text (the app) | 0.91 | 0.98 | 1.00 | 0.94 | 0.84 |

**Screenshot text queries (34)**

| Method | Hit@1 | Hit@5 | Hit@10 | MRR | P@10 |
|---|:---:|:---:|:---:|:---:|:---:|
| ViT-B-16, image only | 0.41 | 0.62 | 0.65 | 0.49 | 0.41 |
| ViT-B-16 + text | 0.62 | 0.85 | 0.91 | 0.71 | 0.72 |
| ViT-B-32, image only | 0.35 | 0.62 | 0.76 | 0.49 | 0.50 |
| ViT-B-32 + text (the app) | 0.68 | 0.94 | 0.94 | 0.76 | 0.79 |

| Method | Hit@1, 95% range | MRR, 95% range | Median ms | p95 ms | Unjudged results |
|---|:---:|:---:|:---:|:---:|:---:|
| ViT-B-16, image only | 0.55 to 0.73 | 0.63 to 0.80 | 26.1 | 31.3 | 0 |
| ViT-B-16 + text | 0.61 to 0.81 | 0.73 to 0.87 | 26.7 | 31.2 | 0 |
| ViT-B-32, image only | 0.59 to 0.78 | 0.69 to 0.84 | 26.6 | 32.1 | 0 |
| ViT-B-32 + text (the app) | 0.74 to 0.90 | 0.81 to 0.93 | 28.1 | 36.7 | 1 |
