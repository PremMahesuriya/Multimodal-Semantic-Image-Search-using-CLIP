# Design — Semantic Image Search (React UI)

Companion to `PRD.md` and `architecture.md`. Covers UX, layout, components, states, and frontend conventions.

---

## 1. Design principles

1. **Search first.** The search box is the product. Everything else is secondary.
2. **Fast and calm.** Thumbnails load quickly; no layout jumps; no spinners that flash for < 150 ms.
3. **Honest results.** Never imply certainty the model doesn't have. Scores are hidden by default and shown only in dev mode.
4. **Keyboard-friendly.** Every core action works without a mouse.
5. **Boring tech.** Plain React + TypeScript, minimal dependencies.

## 2. Stack

| Concern | Choice |
|---|---|
| Framework | React 19 + Vite + TypeScript (strict) |
| Styling | Tailwind CSS with CSS-variable design tokens |
| Server state | TanStack Query (caching, cancellation, retry) |
| Routing | None needed for MVP (single page); query lives in `?q=` via `URLSearchParams` |
| Icons | `lucide-react` |
| Tests | Vitest + React Testing Library |

Dev server proxies `/api` to `http://localhost:8000` (see `vite.config.ts`).

## 3. Screen layout

Single page, two states of the same layout.

### 3.1 Home (no query yet)
```
┌────────────────────────────────────────────────────────┐
│ ▣ ClipSearch                   10,767 photos ⟳ [+ Add] │
│                                                        │
│ Describe the photo                                     │
│ you're looking for                                     │
│ [ 🔍 a zebra near some trees               | Search ]  │
│                                                        │
│ What a sentence finds in your library                  │
│ surfer riding a wave →  ■▓▓▓■▓▓▓■▓▓▓■▓▓▓■▓▓▓■▓▓▓■▓▓▓■▓ │
│ pink lotus in water  →  ■▓▓▓■▓▓■▓▓▓■▓▓▓■▓▓▓■▓▓▓■▓▓▓■▓▓ │
│ Or try  people playing soccer   sunset over ocean  …   │
└────────────────────────────────────────────────────────┘
```
The strips are live searches of the user's own library, not stock pictures. Each row is one link to that search.

### 3.2 Results
```
┌────────────────────────────────────────────────────────┐
│ ▣ ClipSearch  [ 🔍 dog catching a frisbee ✕ |🔍]  …    │
├────────────────────────────────────────────────────────┤
│ [All collections ▾] [Any|▭|▯|□] [☐ Large]  24 in 42 ms │
│ ▓▓▓▓▓▓▓ ▓▓▓▓ ▓▓▓▓▓▓▓▓ ▓▓▓▓▓▓   ← contact sheet: rows    │
│ 1 a.jpg 2 b  3 c.jpg  4 d.jpg    of one height          │
│                      [Show more]                       │
└────────────────────────────────────────────────────────┘
```
The header with the search field stays pinned to the top once there is a query.

## 4. Components

| Component | Responsibility | Key props / notes |
|---|---|---|
| `SearchPage` | Composes everything | URL state comes from `useSearchUrl` |
| `SearchBar` | Own input text, submit on Enter, clear button, `/` or Ctrl+K focuses it | `query`, `onSubmit`, `onClear`, `large` |
| `ExampleStrip` | One example sentence with its live results as a film strip | Sentences in `lib/examples.ts` |
| `FilterBar` | Collection, shape and minimum size | Collections come from `/api/folders` |
| `ResultGrid` / `ImageCard` | Contact sheet of results in three views | Real `<button>`s; actions appear on hover or focus |
| `ResultMeta` | Result count, time and view switch | Count is `aria-live="polite"` |
| `Dialog` | Native `<dialog>` wrapper used by both dialogs | Browser handles focus and Esc |
| `Lightbox` | Dark full-screen viewer with details and a strip of all results | ←/→ and S |
| `UploadModal` | Add files or a folder, with progress | Sends 16 files at a time |
| `EmptyLibrary` | Shown when `indexed_images === 0` | Add photos, or the ingest command |
| `NoResults` | Shown when nothing passes the filters | Offers to clear them |
| `ErrorBanner` | Network/server error with "Try again" | |
| `IndexStatusPill` | Photo count, scan progress and rescan button | Polls `/api/ingest/status` only while running |

## 5. State model

URL is the source of truth for the query.

```ts
// SearchPage
const [params, setParams] = useSearchParams-like(URLSearchParams)
const q = params.get("q") ?? ""

// hooks/useSearch.ts
useQuery({
  queryKey: ["search", q, k],
  queryFn: ({ signal }) => api.search(q, k, signal),
  enabled: q.trim().length > 0,
  staleTime: 5 * 60_000,
  placeholderData: keepPreviousData,   // avoid flashing empty grid between queries
})
```

- Submit on **Enter** only (no search-as-you-type in MVP; text encoding is cheap but results churn is distracting).
- Cancel in-flight requests with `AbortSignal` when a new query is submitted.
- Lightbox state is local (`openIndex: number | null`); optionally reflected as `#id` later.

## 6. UI states

| State | Trigger | UI |
|---|---|---|
| Initial | No `q` | Landing + example queries |
| Loading (first) | `q` set, no data | Skeleton grid (12 placeholders). Delay skeleton by 150 ms to avoid flash |
| Loading (refetch) | New `q`, previous data exists | Keep old grid dimmed (`opacity-60`) |
| Success | ≥ 1 result | Grid + `ResultMeta` |
| No results | 0 results (or all below threshold) | `NoResults` with tips |
| Empty library | `/api/health` → `indexed_images = 0` | `EmptyLibrary` with the ingest command |
| Error | Network/5xx | `ErrorBanner` + Retry; keep previous results visible if any |
| Query too long | > 300 chars | Inline validation message; don't call API |

## 7. Interactions and shortcuts

| Key | Action |
|---|---|
| `/` or `Ctrl+K` | Focus search bar |
| `1` / `2` / `3` | Large photos, small photos, list |
| `Enter` | Run search |
| `Esc` | Close lightbox; if closed, blur search bar |
| `←` / `→` | Prev/next image in lightbox |
| `S` | Find photos similar to the one in the lightbox |
| Click card | Open lightbox |
| Click "Find similar" | Replace results with similar images; the source photo is shown above them with a Back button |

## 8. Visual design

The theme is **the digital light table**: photos laid out on a lit surface, film-black around the strips and the viewer. The interface itself stays neutral so the photos are the colour on the page.

### 8.1 Tokens (`@theme` in `src/index.css`)

| Token | Use |
|---|---|
| `table`, `glass`, `line` | Page, raised surfaces, dividers |
| `ink`, `ink-soft`, `ink-faint` | Text on light surfaces, main button |
| `film`, `film-raised`, `film-line`, `film-text`, `film-faint` | Film strips and the viewer |
| `edge` | Amber frame numbers on film: the result's rank |
| `marker` | Yellow. Only means "chosen" or "do this next" |
| `danger`, `ok` | Errors and success |

There is one theme. A light table is light by nature, and the viewer is always dark so photos are judged against black.

### 8.2 Typography
Archivo Variable, bundled with the app so nothing is fetched from the internet. Its width axis does the work of a second typeface: wide for headings (`.type-wide`), narrow for frame numbers (`.type-edge`).

### 8.3 Contact sheet
- Flex rows of one shared height; each photo's width follows its real `width / height` (clamped to 0.56–2.2), so photos are barely cropped and nothing jumps while they load.
- Row height comes from `--row`, which the small view and phones reduce.
- Images: `loading="lazy"`, `decoding="async"`.

### 8.4 Motion
Photos fade up like a print in a developer tray (420 ms); controls fade in 120 ms. `prefers-reduced-motion` turns both off.

## 9. Accessibility

- Search input has a visible label (visually hidden is fine) and `role="search"` on the form.
- `ResultMeta` is an `aria-live="polite"` region so screen readers announce result counts.
- Cards are `<button>`s (not clickable divs) with `aria-label="Open {filename}"`.
- Photos sit inside buttons labelled with the filename, so the image itself has an empty `alt`. Don't fake descriptions.
- Dialogs use native `<dialog>` with `showModal()`: focus stays inside and returns to the opening control on close.
- Colour contrast ≥ WCAG AA. Visible focus rings (never `outline: none` without a replacement).

## 10. Responsive behaviour

| Width | Behaviour |
|---|---|
| < 640 px | About 2 photos per row, search field on its own line, shape filter shows icons only, viewer details below the photo |
| 640–1024 px | 3–4 photos per row |
| > 1024 px | 4–6 photos per row, viewer details beside the photo; max content width 1400 px |

## 11. Frontend conventions

- **Types mirror the API.** `src/api/types.ts` must match `backend/app/schemas.py`. Change both in the same PR.
- **One API client.** All `fetch` calls go through `src/api/client.ts` (base URL, error normalisation, abort support). No `fetch` inside components.
- **No `any`.** `strict: true`; use `unknown` and narrow.
- **Function components + hooks only.** Co-locate small components; extract when reused or > ~150 lines.
- **Don't store server data in `useState`.** Use TanStack Query.
- **File naming:** `PascalCase.tsx` for components, `camelCase.ts` for modules/hooks.

## 12. Performance budget

- First contentful paint < 1 s on localhost; bundle < 200 KB gzipped (no UI kit; icons tree-shaken).
- Grid of 100 thumbnails (512 px JPEG, ~40–80 KB each) should feel instant on LAN; rely on lazy loading rather than virtualization (k ≤ 100).

## 13. Dev-only tooling

- `?dev=1` shows scores, the active `model_id` and the "Export feedback" button.
- This is for tuning thresholds and debugging; hide it from the default experience.

## 14. Out of scope (UI, MVP)

Auth, settings panel, multi-select/export, user-made albums, dark theme for the whole app.
