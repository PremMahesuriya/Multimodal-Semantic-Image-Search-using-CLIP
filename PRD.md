# PRD — Semantic Image Search (CLIP)

| | |
|---|---|
| Status | Draft v0.1 |
| Owner | Prem |
| Last updated | 2026-10-26 |
| Companion docs | `architecture.md`, `design.md`, `phases.md`, `.cursorrules` |

---

## 1. Summary

A self-hosted web app that lets a user search a collection of images with natural-language queries ("dog catching a frisbee on a beach", "whiteboard with a network diagram") instead of filenames, tags, or manually added labels.

Images and text queries are embedded into the same vector space with a CLIP-family model. Search is a nearest-neighbour lookup over precomputed image embeddings.

## 2. Problem and honest positioning

Searching a large image folder by filename or hand-made tags is slow and brittle. Semantic search fixes that.

**This is not a novel product.** Google Photos, Apple Photos, Immich (self-hosted), and multimodal vector DBs (Weaviate, Marqo, Qdrant) already do this. The project is only worth building if it is differentiated on at least one of:

1. **Measured quality**: a built-in evaluation harness (recall@k, MRR) so every change is judged by numbers, not vibes.
2. **Model bake-off**: swap CLIP / OpenCLIP / SigLIP / multilingual models and compare on the *same* ground truth.
3. **Hybrid retrieval** (later): CLIP + OCR text + metadata filters, to cover CLIP's known weaknesses (text in images, negation, counting).
4. **Local and private**: no image ever leaves the machine; works offline after the model is downloaded.

## 3. Target user and collection (ASSUMPTION — confirm)

- **Primary user:** the owner (single user, local machine).
- **Collection:** a personal or project image library, **1k–50k images** of mixed content (photos, screenshots, diagrams).
- **Out of scope for v1:** multi-user accounts, public hosting, collections > 1M images.

> Open question #1 below: which real collection will this be pointed at? The answer determines whether CLIP is even the right tool (e.g. screenshots/documents favour OCR).

## 4. Goals and non-goals

### Goals
- G1. Type a sentence, get relevant images back in < 300 ms (p95) on a laptop CPU for a 50k-image library.
- G2. Zero manual labelling.
- G3. Reproducible quality measurement via an eval harness.
- G4. Re-indexing is safe: vectors are tagged with the model that produced them.
- G5. Simple enough to build solo in about a week for the MVP.

### Non-goals (v1)
- Face recognition / people clustering.
- Image generation or editing.
- Cloud sync, sharing, or multi-tenancy.
- Fine-tuning CLIP (revisit in later phases only if the eval shows a clear gap).
- Mobile app.

## 5. User stories

| ID | As a… | I want to… | So that… |
|---|---|---|---|
| US-1 | user | type a natural-language description | I find an image without remembering its filename |
| US-2 | user | see thumbnails ranked by relevance | I can scan results quickly |
| US-3 | user | open a result at full size | I can verify it's the right image |
| US-4 | user | point the app at a folder and index it | I don't have to upload or label anything |
| US-5 | user | re-run indexing after adding photos | new images become searchable without a full rebuild |
| US-6 | user | click "find similar" on a result | I can explore visually related images |
| US-7 | developer | run an eval over a fixed query set | I know whether a change helped or hurt |
| US-8 | user | be told when nothing matches well | I'm not shown confident-looking garbage |

## 6. Functional requirements

### P0 — MVP
| ID | Requirement |
|---|---|
| FR-1 | Ingest a local folder recursively (JPEG, PNG, WebP) via CLI: `python -m app.ingest --path <dir>`. |
| FR-2 | De-duplicate by content hash; skip and log corrupt/unreadable files without aborting the run. |
| FR-3 | `GET /api/search?q=…&k=…` returns top-k images by cosine similarity (default k=24, max 100). |
| FR-4 | React UI: search box, responsive thumbnail grid, click to open a full-size lightbox. |
| FR-5 | UI shows distinct loading, empty-library, no-results, and error states. |
| FR-6 | Eval CLI reads `eval/queries.json` and reports recall@1/5/10 and MRR. |
| FR-7 | Model is configurable via env; every stored vector records its `model_id`. |

### P1 — Hardening
| ID | Requirement |
|---|---|
| FR-8 | Incremental re-scan: add new files, detect deletions, handle moved/renamed files (by content hash). |
| FR-9 | Ingest runs as a background job with status exposed via API and shown in the UI. |
| FR-10 | Image-to-image search ("find similar"). |
| FR-11 | Score threshold with a "no confident matches" message, calibrated from the eval set. |
| FR-12 | Near-duplicate collapsing / diversification (MMR) in results. |
| FR-13 | Query is mirrored in the URL (`?q=`) so back/forward and sharing work. |
| FR-14 | HEIC support. |

### P2 — Later
OCR + keyword hybrid search (RRF fusion), metadata filters (date, size, folder), multilingual queries, FAISS/Qdrant backend, Docker packaging, user relevance feedback.

## 7. Non-functional requirements

| Area | Requirement |
|---|---|
| Latency | Search p95 < 300 ms at 50k images on CPU (text encode + matmul + DB join). |
| Ingestion | ≥ 10 images/s on CPU for ViT-B-class models; resumable after interruption. |
| Memory | Index for 50k × 512-d float32 ≈ 100 MB in RAM; app total < 2 GB. |
| Privacy | No outbound network calls at runtime (model weights downloaded once). Originals are never modified or copied. |
| Security | Files are served **by ID only**, never by client-supplied path (no path traversal). |
| Portability | Runs on Windows, macOS, Linux; Python 3.11+, Node 20+. |
| Observability | Structured logs for ingest and per-query timing. |

## 8. Success metrics and go/no-go gate

Proposed targets (adjust after the first eval run):

| Metric | MVP target | Notes |
|---|---|---|
| recall@5 | ≥ 0.60 | On ≥ 30 hand-written queries over the real collection |
| recall@10 | ≥ 0.75 | Same set |
| p95 query latency | < 300 ms | 50k images, CPU |
| Time to first result after fresh clone | < 30 min | Includes model download and indexing 5k images |

**Gate:** if recall@5 < 0.40 after trying the model bake-off in `phases.md` Phase 3, stop and re-scope (e.g. add OCR, change collection, or abandon). Do not build more UI on weak retrieval.

## 9. Scope boundaries (MVP vs full)

- **MVP = P0 only:** one folder → embeddings → search → grid → lightbox → eval numbers.
- **Full = P1 + P2.** Do not start P1 until the MVP gate is passed.

## 10. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| CLIP is weak on the chosen collection (screenshots, documents, technical images) | Core value fails | Build the eval set first; run the gate before UI work; plan OCR hybrid |
| No ground truth → tuning by vibes | Wasted effort | Eval set is a Phase 0 deliverable |
| Query always returns *something* | Misleading results | Threshold + "no confident matches" state (FR-11) |
| Switching models invalidates vectors | Silent bad results | `model_id` stored per vector; search only against the active model |
| Near-duplicates flood top results | Poor UX | Collapse/MMR (FR-12) |
| Model weight licences vary | Blocks sharing/commercial use | Record the licence of the chosen checkpoint in `architecture.md` |
| Scope creep (faces, captions, fine-tuning) | Never ships | Non-goals list; phase gates |
| Corrupt/odd formats crash ingestion | Lost time | Per-file try/except, error log, EXIF/colour-mode normalisation |

## 11. Open questions

1. Which real collection will this index first, and roughly how many images?
2. Is this a personal tool, a portfolio piece, or something others will use? (Affects hosting, privacy, and licence choices.)
3. Do queries need to work in languages other than English (e.g. Hindi, Gujarati)? If yes, start with a multilingual model.
4. Is a GPU available for indexing, or CPU only?
5. Is the collection mostly natural photos, or does it include screenshots/documents (which makes OCR a P1 rather than P2)?
