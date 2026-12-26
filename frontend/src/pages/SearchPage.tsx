import React, { useEffect, useState } from 'react';
import { ArrowLeft, Plus } from 'lucide-react';
import { api } from '../api/client';
import { EmptyLibrary } from '../components/EmptyLibrary';
import { ErrorBanner } from '../components/ErrorBanner';
import { ExampleStrip } from '../components/ExampleStrip';
import { FilterBar } from '../components/FilterBar';
import type { ViewMode } from '../components/ImageCard';
import { IndexStatusPill } from '../components/IndexStatusPill';
import { Lightbox } from '../components/Lightbox';
import { NoResults } from '../components/NoResults';
import { ResultGrid } from '../components/ResultGrid';
import { ResultMeta } from '../components/ResultMeta';
import { SearchBar } from '../components/SearchBar';
import { UploadModal } from '../components/UploadModal';
import { useFeedback } from '../hooks/useFeedback';
import { similarImageId, useHealth, useSearch } from '../hooks/useSearch';
import { useSearchUrl } from '../hooks/useSearchUrl';
import { FEATURED_QUERIES, MORE_QUERIES } from '../lib/examples';
import { hasActiveFilters, photoCount } from '../lib/format';

const PAGE_SIZE = 24;
const MAX_RESULTS = 96; // The API returns at most 100
const MIN_PHOTOS_FOR_EXAMPLES = 50; // In a smaller library the examples would show unrelated photos
const VIEW_MODES: ViewMode[] = ['comfortable', 'compact', 'list'];
const VIEW_MODE_KEY = 'clipsearch-view-mode';

export const SearchPage: React.FC = () => {
  const { query, filters, isDevMode, navigate } = useSearchUrl();
  const similarId = similarImageId(query);
  const isTextQuery = query.length > 0 && similarId === null;

  const [viewMode, setViewMode] = useState<ViewMode>(
    () => VIEW_MODES.find((mode) => mode === localStorage.getItem(VIEW_MODE_KEY)) ?? 'comfortable'
  );
  const [limit, setLimit] = useState(PAGE_SIZE);
  const [hideDuplicates, setHideDuplicates] = useState(false);
  const [openIndex, setOpenIndex] = useState<number | null>(null);
  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const [exportStatus, setExportStatus] = useState<string | null>(null);

  const { data: health, isError: isOffline } = useHealth();
  const { data, isLoading, isPlaceholderData, isError, error, refetch } = useSearch(
    query,
    limit,
    filters,
    hideDuplicates
  );
  const { ratings, rate } = useFeedback(query, isTextQuery);

  const results = data?.results ?? [];
  const isLibraryEmpty = health?.indexed_images === 0;
  const openItem = openIndex === null ? undefined : results[openIndex];
  const ratedCount = Object.values(ratings).filter(Boolean).length;

  const changeViewMode = (mode: ViewMode) => {
    setViewMode(mode);
    localStorage.setItem(VIEW_MODE_KEY, mode);
  };

  const goTo = (newQuery: string, newFilters = filters) => {
    setLimit(PAGE_SIZE);
    setOpenIndex(null);
    navigate(newQuery, newFilters);
  };

  const search = (newQuery: string) => {
    goTo(newQuery);
    window.scrollTo(0, 0);
  };
  const goHome = () => goTo('', {});
  // A similar-photos link opened directly has no earlier page to return to
  const goBack = () => (window.history.length > 1 ? window.history.back() : goHome());
  const findSimilar = (imageId: number) => search(`similar:${imageId}`);

  // 1, 2 and 3 switch between large photos, small photos and list
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      const isTyping = ['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement?.tagName ?? '');
      if (isTyping || e.ctrlKey || e.metaKey || e.altKey || document.querySelector('dialog[open]')) return;
      const mode = VIEW_MODES[Number(e.key) - 1];
      if (mode) changeViewMode(mode);
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  const handleExportFeedback = async () => {
    try {
      const { exported_queries } = await api.exportFeedback();
      setExportStatus(`Exported ${exported_queries} ${exported_queries === 1 ? 'query' : 'queries'}`);
    } catch {
      setExportStatus('Export failed');
    }
    setTimeout(() => setExportStatus(null), 4000);
  };

  return (
    <div className="flex min-h-screen flex-col">
      <header className={query ? 'sticky top-0 z-30 border-b border-line bg-glass' : ''}>
        <div className="mx-auto flex max-w-[1400px] flex-wrap items-center gap-x-6 gap-y-3 px-4 py-3 sm:px-8">
          <a
            href="/"
            onClick={(e) => {
              if (e.metaKey || e.ctrlKey || e.shiftKey) return;
              e.preventDefault();
              goHome();
            }}
            className="flex items-center gap-2.5"
          >
            <img src="/favicon.svg" alt="" className="size-7" />
            <span className="type-wide text-lg font-bold">ClipSearch</span>
          </a>

          {query && (
            <div className="order-last w-full md:order-none md:w-auto md:max-w-2xl md:flex-1">
              <SearchBar query={similarId === null ? query : ''} onSubmit={search} onClear={goHome} />
            </div>
          )}

          <div className="ml-auto flex items-center gap-3">
            <IndexStatusPill />
            <button type="button" onClick={() => setIsUploadOpen(true)} className="btn" aria-label="Add photos">
              <Plus aria-hidden className="size-4" />
              <span className="hidden sm:inline">Add photos</span>
            </button>
          </div>
        </div>
      </header>

      {!query ? (
        <main className="mx-auto w-full max-w-[1400px] flex-1 px-4 pt-8 pb-16 sm:px-8 sm:pt-14">
          <h1 className="type-wide max-w-[17ch] text-[clamp(2.1rem,5vw,4rem)] leading-[1.02] font-bold text-balance">
            Describe the photo you’re looking for
          </h1>
          <p className="mt-5 max-w-xl text-lg text-ink-soft">
            {isLibraryEmpty || !health
              ? 'ClipSearch finds photos by what they show, not by file name. '
              : `ClipSearch looks through ${photoCount(health.indexed_images)} for what they show, not what they’re called. `}
            Everything stays on this computer.
          </p>
          <div className="mt-8 max-w-3xl">
            <SearchBar query="" onSubmit={search} onClear={() => {}} autoFocus large />
          </div>

          {isOffline && (
            <p role="alert" className="mt-8 max-w-3xl rounded-md border border-danger bg-glass p-4">
              <strong className="font-semibold text-danger">The ClipSearch server is not running.</strong> Start it with{' '}
              <code>run_backend.bat</code>. This page connects by itself once the server is ready.
            </p>
          )}

          {isLibraryEmpty && (
            <div className="mt-14">
              <EmptyLibrary onAddPhotos={() => setIsUploadOpen(true)} />
            </div>
          )}

          {health && !isOffline && health.indexed_images >= MIN_PHOTOS_FOR_EXAMPLES && (
            <section aria-labelledby="examples" className="mt-14 sm:mt-16">
              <h2 id="examples" className="text-ink-soft">
                What a sentence finds in your library
              </h2>
              <div className="mt-5 flex flex-col gap-9 md:-mr-8 md:gap-6">
                {FEATURED_QUERIES.map((example) => (
                  <ExampleStrip
                    key={example}
                    query={example}
                    href={`?q=${encodeURIComponent(example)}`}
                    onSelect={search}
                  />
                ))}
              </div>
              <p className="mt-10 flex flex-wrap items-baseline gap-x-5 gap-y-2">
                <span className="text-ink-soft">Or try</span>
                {MORE_QUERIES.map((example) => (
                  <button
                    key={example}
                    type="button"
                    onClick={() => search(example)}
                    className="py-1 font-semibold underline decoration-line decoration-2 underline-offset-4 hover:decoration-ink"
                  >
                    {example}
                  </button>
                ))}
              </p>
            </section>
          )}
        </main>
      ) : (
        <main className="mx-auto w-full max-w-[1400px] flex-1 px-4 pt-6 pb-16 sm:px-8">
          {similarId === null ? (
            <h1 className="sr-only">Photos for “{query}”</h1>
          ) : (
            <div className="mb-6 flex flex-wrap items-center gap-4">
              <img src={`/api/images/${similarId}/thumb`} alt="" className="h-20 rounded-[2px] ring-4 ring-marker" />
              <div>
                <h1 className="type-wide text-2xl font-semibold">Photos similar to this one</h1>
                <label className="mt-1.5 inline-flex items-center gap-2 text-sm text-ink-soft">
                  <input
                    type="checkbox"
                    checked={hideDuplicates}
                    onChange={(e) => setHideDuplicates(e.target.checked)}
                    className="size-4 accent-ink"
                  />
                  Hide near-duplicates
                </label>
              </div>
              <button type="button" onClick={goBack} className="btn sm:ml-auto">
                <ArrowLeft aria-hidden className="size-4" />
                Back
              </button>
            </div>
          )}

          <div className="mb-5 flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
            <FilterBar filters={filters} onChange={(newFilters) => goTo(query, newFilters)} />
            <ResultMeta
              count={results.length}
              tookMs={data?.took_ms}
              modelId={data?.model_id}
              devMode={isDevMode}
              viewMode={viewMode}
              onViewModeChange={changeViewMode}
            />
          </div>

          {isDevMode && ratedCount > 0 && (
            <div className="mb-5 flex items-center gap-3 text-sm">
              <button
                type="button"
                onClick={handleExportFeedback}
                className="btn"
                title="Add good matches to the evaluation queries"
              >
                Export feedback ({ratedCount})
              </button>
              <span role="status">{exportStatus}</span>
            </div>
          )}

          {isError && (
            <div className="mb-6">
              <ErrorBanner message={error.message} onRetry={() => refetch()} />
            </div>
          )}
          {!isLoading && !isError && results.length === 0 && (
            <NoResults hasFilters={hasActiveFilters(filters)} onClearFilters={() => goTo(query, {})} />
          )}

          <ResultGrid
            results={results}
            ratings={ratings}
            viewMode={viewMode}
            isLoading={isLoading}
            isStale={isPlaceholderData}
            devMode={isDevMode}
            onOpen={setOpenIndex}
            onFindSimilar={findSimilar}
            onFeedback={isTextQuery ? rate : undefined}
          />

          {results.length >= limit && limit < MAX_RESULTS && (
            <div className="mt-10 flex justify-center">
              <button type="button" onClick={() => setLimit(limit + PAGE_SIZE)} className="btn px-6">
                Show more
              </button>
            </div>
          )}
        </main>
      )}

      {openItem && openIndex !== null && (
        <Lightbox
          items={results}
          currentIndex={openIndex}
          rating={ratings[openItem.id] ?? 0}
          devMode={isDevMode}
          onClose={() => setOpenIndex(null)}
          onNavigate={setOpenIndex}
          onFindSimilar={findSimilar}
          onFeedback={isTextQuery ? rate : undefined}
        />
      )}
      {isUploadOpen && <UploadModal onClose={() => setIsUploadOpen(false)} />}
    </div>
  );
};
