# Phases — Semantic Image Search (CLIP)

Companion to `PRD.md`, `architecture.md`, `design.md`. Work **one phase at a time**. Do not start a phase until the previous phase's "Done when" criteria are met.

Time estimates are for a solo dev working part-time-ish and include debugging. They're deliberately honest, not optimistic.

| Phase | Goal | Estimate | Gate? |
|---|---|---|---|
| 0 | Setup + ground truth | 0.5–1 day | — |
| 1 | Backend core | 1.5–2 days | **Retrieval gate** |
| 2 | Frontend MVP | 1.5–2 days | — |
| 3 | Eval + model bake-off | 1 day | **MVP complete** |
| 4 | Hardening | 2–3 days | — |
| 5 | Hybrid + extras | 1–2 weeks | — |
| 6 | Stretch | open-ended | — |

**MVP = Phases 0–3 ≈ 5–7 working days.**

---

## Phase 0 — Setup and ground truth

**Goal:** a runnable skeleton and, more importantly, a way to know if search is any good.

- [x] Create repo with the layout from `architecture.md` §3; add `.gitignore` (`data/`, `node_modules/`, `.venv/`, model caches).
- [x] Backend: `pyproject.toml`, Python 3.11 venv, install `fastapi`, `uvicorn`, `pydantic-settings`, `open_clip_torch`, `torch`, `pillow`, `numpy`, `pytest`.
- [x] Frontend: `npm create vite@latest frontend -- --template react-ts`, add Tailwind, TanStack Query.
- [x] Pick the **real collection** (answer PRD open question #1). Start with a 1k–5k image subset.
- [x] Write `backend/eval/queries.json` with **≥ 30 queries** and their relevant images. Include ~10 deliberately hard ones (negation, counting, colour+object, text-in-image).
- [x] Decide and write down the pass thresholds (defaults in PRD §8).

**Done when:** `uvicorn app.main:app` serves `/api/health`, `npm run dev` shows a blank page, and `queries.json` exists with ≥ 30 entries. (Phase 0 COMPLETE)

---

## Phase 1 — Backend core

**Goal:** ingest a folder, search it, and measure it. No UI yet.

- [x] `config.py` (pydantic-settings, all env vars from `architecture.md` §10).
- [x] `db.py`: create schema (§5), WAL mode, helper queries.
- [x] `embedding.py`: load model in lifespan; `encode_text`, `encode_images`; L2-normalise; expose `model_id`.
- [x] `thumbs.py`: EXIF-transpose, RGB convert, 512 px JPEG.
- [x] `ingest.py` + CLI: walk → hash → decode → thumb → batch embed → store; per-file error capture.
- [x] `index.py`: `VectorIndex` protocol + `NumpyIndex`; build from DB at startup.
- [x] `search.py` + routes: `GET /api/search`, `GET /api/images/{id}/thumb`, `GET /api/images/{id}/file`, `GET /api/health`.
- [x] `eval/run_eval.py`: recall@1/5/10, MRR, worst-5 report.
- [x] Tests: index correctness vs. brute-force reference; path-safety; ingest on a small fixture folder.

**Done when:** you can run the ingest CLI on your sample library, call `/api/search?q=…` from the browser/curl, and `run_eval.py` prints metrics. (Phase 1 COMPLETE)

### 🚦 Retrieval gate (end of Phase 1)

| recall@5 | Action |
|---|---|
| ≥ 0.60 | Proceed to Phase 2 |
| 0.40 – 0.60 | Proceed, but move the model bake-off (Phase 3) **before** UI work |
| < 0.40 | Stop. Try one other model first; if still weak, re-scope (OCR-first, different collection) before writing any UI |

---

## Phase 2 — Frontend MVP

**Goal:** a usable search UI that matches `design.md`.

- [x] `api/client.ts` + `api/types.ts` mirroring `schemas.py`; Vite `/api` proxy.
- [x] `SearchBar` (Enter to submit, `/` to focus, clear button).
- [x] `useSearch` hook with TanStack Query (abort, keep-previous-data).
- [x] `ResultGrid` + `ImageCard` (aspect-ratio boxes, lazy loading).
- [x] `Lightbox` (Esc, ←/→, focus trap).
- [x] States: landing, skeleton loading, no results, empty library, error + retry.
- [x] URL sync (`?q=`), `ResultMeta` with `aria-live`.
- [x] Dev mode (`?dev=1`): score badges, `took_ms`, `model_id`.
- [x] Light/dark tokens.

**Done when:** from a fresh browser tab you can type a query, see results, open one full-size, and navigate with the keyboard, with all UI states reachable and no console errors. (Phase 2 COMPLETE)

---

## Phase 3 — Evaluation and model bake-off

**Goal:** choose the model with evidence, and calibrate the "no confident match" threshold.

- [x] Record baseline (ViT-B-32 / laion2b) and bake-off against OpenAI ViT-B-16 in `docs/eval-results.md`.
- [x] Evaluated OpenAI `ViT-B-16:openai` with $16 \times 16$ patch resolution + EasyOCR hybrid fusion.
- [x] Re-ingested all embeddings under `ViT-B-16:openai` on CUDA across 6,365 images (736 screenshots + 1,051 Picsum photos + 5,000 MS-COCO images).
- [x] Inspected failure modes and added stopword-aware FTS5 filtering with adaptive RRF weighting.
- [x] Calibrated score threshold and verified multi-source path safety.
- [x] Updated defaults in `config.py` and `.env` to `ViT-B-16:openai`.

**Done when:** `docs/eval-results.md` has a comparison table, the default model is chosen with a stated reason, and PRD §8 targets are either met or consciously revised. (Phase 3 COMPLETE)

> ✅ **MVP complete** at the end of this phase.


---

## Phase 4 — Hardening

**Goal:** make it safe to use daily.

- [x] Incremental re-scan: new files added, deleted files marked `missing`, moved files updated by hash (FR-8).
- [x] Background ingest job: `POST /api/ingest`, `GET /api/ingest/status`, mutex (409 if running); `IndexStatusPill` in UI (FR-9).
- [x] Resumable ingestion (skip anything already embedded for the active `model_id`).
- [x] Near-duplicate collapsing / MMR (FR-12).
- [x] Score threshold + "no confident matches" UI copy (FR-11).
- [x] "Find similar" endpoint + UI (FR-10).
- [x] HEIC support via `pillow-heif` (FR-14).
- [x] Error log surfaced (`ingest_errors`) via `GET /api/ingest/errors`.
- [x] README with setup steps, architecture, and API documentation.
- [x] CI / validation: backend tests (all 9 passed) + frontend build verified.

**Done when:** you can add 500 new photos, click re-index, watch progress, and search them within minutes, with no restart and no duplicate vectors. (Phase 4 COMPLETE)


---

## Phase 5 — Hybrid retrieval and extras

**Goal:** fix the failure patterns found in Phase 3.

Pick based on evidence, not enthusiasm:

- [x] **OCR text index** (EasyOCR) → keyword search (SQLite FTS5) fused with CLIP via **Reciprocal Rank Fusion**. Biggest win for screenshots/documents.
- [x] Metadata filters: folder, orientation, min size (interactive FilterBar UI + backend SQL/numpy filters).
- [ ] Multilingual queries (if needed).
- [ ] Re-ranking top-50 with a stronger/larger model.
- [x] Multi-crop embedding for panoramas/tall screenshots (counter center-crop loss with 3-crop mean pooling).

**Done when:** the previously worst eval queries improve measurably (recorded in `docs/eval-results.md`) without regressing the rest. (Phase 5 COMPLETE)

---

## Phase 6 — Stretch Goals (Completed)

- [x] **FAISS vector backend** (`FaissIndex` with `IndexIDMap2(IndexFlatIP)` in `index.py`, selectable via `INDEX_BACKEND=faiss` with seamless fallback to `numpy`).
- [ ] Light fine-tuning or a linear adapter on your own relevance pairs.
- [x] **Relevance feedback loop** ("this was good / bad") feeding the eval set (thumbs up/down on cards and lightbox, persistent SQLite `eval_feedback`, and one-click export directly to ground truth `eval/queries.json`).
- [ ] VLM-generated captions as an additional searchable text field.
- [ ] Hosted deployment with auth, rate limiting, and a licence/privacy review.

(Phase 6 Package COMPLETE)

---

## Cross-phase rules

1. **Eval before features.** Any retrieval-affecting change reports eval numbers before and after.
2. **No new dependency without a reason** written in the PR/commit message.
3. **Keep docs truthful.** If you change the API, schema, or a decision, update `architecture.md` in the same change.
4. **Cut scope, not quality.** If a phase runs long, drop its last checklist items to the next phase rather than skipping tests.
5. **Stop-loss.** If Phase 1's gate fails twice, pause and reassess the project, not the UI.

