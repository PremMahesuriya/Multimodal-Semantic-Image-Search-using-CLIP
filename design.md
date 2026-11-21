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
| Framework | React 18 + Vite + TypeScript (strict) |
| Styling | Tailwind CSS with CSS-variable design tokens |
| Server state | TanStack Query (caching, cancellation, retry) |
| Routing | None needed for MVP (single page); query lives in `?q=` via `URLSearchParams` |
| Icons | `lucide-react` |
| Tests | Vitest + React Testing Library |

Dev server proxies `/api` to `http://localhost:8000` (see `vite.config.ts`).

## 3. Screen layout

Single page, two states of the same layout.

### 3.1 Landing (no query yet)
```
┌────────────────────────────────────────────────────────┐
│                                          [index status]│
│                                                        │
│                   Search your images                   │
│        ┌──────────────────────────────────────┐        │
│        │ 🔍  Describe what you're looking for  │        │
│        └──────────────────────────────────────┘        │
│        Try: "sunset over water"  "whiteboard diagram"  │
│                                                        │
└────────────────────────────────────────────────────────┘
```

### 3.2 Results
```
┌────────────────────────────────────────────────────────┐
│ ┌────────────────────────────────────┐   [index status]│
│ │ 🔍 dog catching a frisbee          │ ✕               │
│ └────────────────────────────────────┘                 │
│ 24 results · 42 ms                                     │
│ ┌────┐ ┌──────┐ ┌────┐ ┌────┐                          │
│ │    │ │      │ │    │ │    │   ← responsive grid      │
│ └────┘ └──────┘ └────┘ └────┘                          │
└────────────────────────────────────────────────────────┘
```
The search bar stays pinned at the top (sticky) once results exist.

## 4. Components

| Component | Responsibility | Key props / notes |
|---|---|---|
| `SearchPage` | Owns query state, syncs with URL, composes everything | |
| `SearchBar` | Controlled input, submit on Enter, clear button, `/` focuses it | `value`, `onSubmit`, `onClear`, `autoFocus` |
| `ExampleQueries` | Clickable suggested queries on landing | Static list in `lib/examples.ts` |
| `ResultGrid` | Responsive grid of `ImageCard`s | `results`, `onOpen(index)` |
| `ImageCard` | Thumbnail with fixed aspect-ratio box from `width/height`, lazy loaded | Hover shows filename; `DevScoreBadge` in dev mode |
| `Lightbox` | Modal full-size viewer with prev/next, filename, close | Focus-trapped; Esc closes; ←/→ navigate |
| `ResultMeta` | "24 results · 42 ms" line, `aria-live="polite"` | |
| `EmptyLibrary` | Shown when `indexed_images === 0` with indexing instructions | |
| `NoResults` | Shown when the API returns 0 results or all below threshold | Suggests rephrasing |
| `ErrorBanner` | Network/server error with Retry | |
| `IndexStatusPill` | Small header pill: "12,034 images" or "Indexing 640/5000…" | Polls `/api/ingest/status` only while running (P1) |
| `DevScoreBadge` | Shows cosine score on cards | Visible only when `?dev=1` |
| `SimilarButton` (P1) | "Find similar" on a card/lightbox | Calls `/api/search/similar` |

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
| `/` | Focus search bar (when not typing in an input) |
| `Enter` | Run search |
| `Esc` | Close lightbox; if closed, blur search bar |
| `←` / `→` | Prev/next image in lightbox |
| Click card | Open lightbox |
| Click "Find similar" (P1) | Replace results with similar images; show a chip "Similar to <filename>" with ✕ to return |

## 8. Visual design

### 8.1 Tokens (CSS variables, mapped into Tailwind theme)
```css
:root {
  --bg: #fafafa;
  --surface: #ffffff;
  --text: #111827;
  --text-muted: #6b7280;
  --border: #e5e7eb;
  --accent: #4f46e5;
  --accent-contrast: #ffffff;
  --danger: #dc2626;
  --radius: 12px;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0b0d12;
    --surface: #12151c;
    --text: #f3f4f6;
    --text-muted: #9ca3af;
    --border: #232733;
    --accent: #818cf8;
    --accent-contrast: #0b0d12;
    --danger: #f87171;
  }
}
```
Supports light and dark via `prefers-color-scheme`; no manual toggle in MVP.

### 8.2 Typography
System font stack (`ui-sans-serif, system-ui, …`). Sizes: title 28–32 px, search input 18 px, meta 13–14 px.

### 8.3 Grid
- CSS grid with `grid-template-columns: repeat(auto-fill, minmax(180px, 1fr))`, `gap: 12px`.
- Each card reserves its box using `aspect-ratio: width / height` from the API (clamped between 3:4 and 16:9 for visual rhythm) so nothing jumps when images load.
- Thumbnails use `object-fit: cover`; the lightbox uses `object-fit: contain`.
- Images: `loading="lazy"`, `decoding="async"`.

### 8.4 Motion
Subtle only: 120 ms opacity/scale on card hover; 150 ms fade for lightbox. Respect `prefers-reduced-motion`.

## 9. Accessibility

- Search input has a visible label (visually hidden is fine) and `role="search"` on the form.
- `ResultMeta` is an `aria-live="polite"` region so screen readers announce result counts.
- Cards are `<button>`s (not clickable divs) with `aria-label="Open {filename}"`.
- `alt` text = filename until captions exist (don't fake descriptions).
- Lightbox: `role="dialog"`, `aria-modal="true"`, focus trap, restore focus to the originating card on close.
- Colour contrast ≥ WCAG AA in both themes. Visible focus rings (never `outline: none` without a replacement).

## 10. Responsive behaviour

| Width | Behaviour |
|---|---|
| < 640 px | 2-column grid, search bar full width, lightbox is full-screen |
| 640–1024 px | 3–4 columns |
| > 1024 px | 5+ columns; max content width ~1400 px |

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

- `?dev=1` shows score badges, `took_ms`, and the active `model_id` in a footer.
- This is for tuning thresholds and debugging; hide it from the default experience.

## 14. Out of scope (UI, MVP)

Auth, settings panel, folder picker in the browser, drag-and-drop upload, multi-select/export, collections/albums, themes beyond system light/dark.
