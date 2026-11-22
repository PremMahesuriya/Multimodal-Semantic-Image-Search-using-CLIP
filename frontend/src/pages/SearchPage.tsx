import React, { useState, useEffect, useCallback } from 'react';
import { SearchBar } from '../components/SearchBar';
import { IndexStatusPill } from '../components/IndexStatusPill';
import { ResultGrid } from '../components/ResultGrid';
import { ResultMeta } from '../components/ResultMeta';
import { Lightbox } from '../components/Lightbox';
import { EmptyLibrary } from '../components/EmptyLibrary';
import { NoResults } from '../components/NoResults';
import { ErrorBanner } from '../components/ErrorBanner';
import { FilterBar } from '../components/FilterBar';
import { UploadModal } from '../components/UploadModal';
import { useTheme } from '../hooks/useTheme';
import type { ViewMode } from '../components/ImageCard';
import type { SearchFilters } from '../api/types';
import { SEARCH_CATEGORIES, EXAMPLE_QUERIES } from '../lib/examples';
import { useSearch, useHealth } from '../hooks/useSearch';
import { api } from '../api/client';
import {
  Camera,
  Terminal,
  Laptop,
  Mountain,
  FileCode,
  ThumbsUp,
  ArrowRight,
  FolderOpen,
  Plus,
  Upload,
} from 'lucide-react';

export const SearchPage: React.FC = () => {
  // Ensure pure light theme
  useTheme();

  // 1. Read query and dev mode from URL
  const [urlParams, setUrlParams] = useState(() => new URLSearchParams(window.location.search));
  const activeQuery = urlParams.get('q') || '';
  const isDevMode = urlParams.get('dev') === '1';

  // View mode preference stored in localStorage
  const [viewMode, setViewMode] = useState<ViewMode>(() => {
    return (localStorage.getItem('clipsearch-view-mode') as ViewMode) || 'comfortable';
  });

  const handleViewModeChange = (mode: ViewMode) => {
    setViewMode(mode);
    localStorage.setItem('clipsearch-view-mode', mode);
  };

  const getFiltersFromParams = (params: URLSearchParams): SearchFilters => {
    const folder = params.get('folder') || undefined;
    const orientation = (params.get('orientation') as SearchFilters['orientation']) || undefined;
    const min_width = params.get('min_width') ? parseInt(params.get('min_width')!, 10) : undefined;
    const min_height = params.get('min_height') ? parseInt(params.get('min_height')!, 10) : undefined;
    return { folder, orientation, min_width, min_height };
  };

  const [filters, setFilters] = useState<SearchFilters>(() =>
    getFiltersFromParams(new URLSearchParams(window.location.search))
  );

  // Controlled input value
  const [inputValue, setInputValue] = useState(activeQuery);

  // Lightbox state
  const [lightboxIndex, setLightboxIndex] = useState<number | null>(null);

  // Upload modal state
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);

  // Feedback state
  const [feedbackMap, setFeedbackMap] = useState<Record<number, number>>({});
  const [exportStatus, setExportStatus] = useState<string | null>(null);

  // Global keyboard shortcuts for view switching (1, 2, 3)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      const isInput = ['INPUT', 'TEXTAREA'].includes(document.activeElement?.tagName || '');
      if (isInput || lightboxIndex !== null || isUploadModalOpen) return;

      if (e.key === '1') {
        handleViewModeChange('comfortable');
      } else if (e.key === '2') {
        handleViewModeChange('compact');
      } else if (e.key === '3') {
        handleViewModeChange('list');
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [lightboxIndex, isUploadModalOpen]);

  // Load feedback for active query
  useEffect(() => {
    let cancelled = false;
    if (activeQuery.trim()) {
      api.getQueryFeedback(activeQuery)
        .then((data) => {
          if (!cancelled && data) {
            const numMap: Record<number, number> = {};
            for (const [k, v] of Object.entries(data)) {
              numMap[parseInt(k, 10)] = v;
            }
            setFeedbackMap(numMap);
          }
        })
        .catch(() => {});
    }
    return () => {
      cancelled = true;
    };
  }, [activeQuery]);

  const handleFeedback = async (imageId: number, rating: number) => {
    setFeedbackMap((prev) => ({
      ...prev,
      [imageId]: rating,
    }));
    try {
      await api.submitFeedback(activeQuery, imageId, rating);
    } catch (err) {
      console.error('Failed to submit feedback:', err);
    }
  };

  const handleExportFeedback = async () => {
    try {
      const res = await api.exportFeedback();
      setExportStatus(`Exported ${res.exported_queries} query set(s)!`);
      setTimeout(() => setExportStatus(null), 4000);
    } catch {
      setExportStatus('Failed to export feedback.');
      setTimeout(() => setExportStatus(null), 4000);
    }
  };

  // Sync state if user navigates back/forward
  useEffect(() => {
    const handlePopState = () => {
      const params = new URLSearchParams(window.location.search);
      setUrlParams(params);
      setInputValue(params.get('q') || '');
      setFilters(getFiltersFromParams(params));
    };
    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  // Update URL helper
  const updateUrl = useCallback((newQuery: string, newFilters: SearchFilters) => {
    const params = new URLSearchParams(window.location.search);
    if (newQuery.trim().length > 0) {
      params.set('q', newQuery.trim());
    } else {
      params.delete('q');
    }

    if (newFilters.folder) {
      params.set('folder', newFilters.folder);
    } else {
      params.delete('folder');
    }

    if (newFilters.orientation) {
      params.set('orientation', newFilters.orientation);
    } else {
      params.delete('orientation');
    }

    if (newFilters.min_width) {
      params.set('min_width', newFilters.min_width.toString());
    } else {
      params.delete('min_width');
    }

    if (newFilters.min_height) {
      params.set('min_height', newFilters.min_height.toString());
    } else {
      params.delete('min_height');
    }

    const newRelativePathQuery = window.location.pathname + (params.toString() ? '?' + params.toString() : '');
    window.history.pushState(null, '', newRelativePathQuery);
    setUrlParams(params);
  }, []);

  // API hooks
  const { data: health, isLoading: isHealthLoading } = useHealth();
  const {
    data: searchData,
    isLoading: isSearchLoading,
    isPlaceholderData,
    isError,
    error,
    refetch,
  } = useSearch(activeQuery, 24, filters);

  const handleSearchSubmit = (queryToSearch: string) => {
    setInputValue(queryToSearch);
    updateUrl(queryToSearch, filters);
  };

  const handleFiltersChange = (newFilters: SearchFilters) => {
    setFilters(newFilters);
    updateUrl(activeQuery, newFilters);
  };

  const handleFindSimilar = (imageId: number) => {
    handleSearchSubmit(`similar:${imageId}`);
  };

  const handleClear = () => {
    setInputValue('');
    setFeedbackMap({});
    updateUrl('', filters);
  };

  const hasActiveQuery = activeQuery.trim().length > 0;
  const isLibraryEmpty = !isHealthLoading && health?.indexed_images === 0;
  const results = searchData?.results || [];

  const getCategoryIcon = (iconName: string) => {
    switch (iconName) {
      case 'terminal':
        return <Terminal className="w-4 h-4 text-gray-500" />;
      case 'laptop':
        return <Laptop className="w-4 h-4 text-gray-500" />;
      case 'mountain':
        return <Mountain className="w-4 h-4 text-gray-500" />;
      case 'camera':
        return <Camera className="w-4 h-4 text-gray-500" />;
      default:
        return <FileCode className="w-4 h-4 text-gray-500" />;
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[var(--bg)] text-[var(--text)]">
      {/* Crisp, Matte Navigation Bar */}
      <header className="sticky top-0 z-30 w-full bg-[var(--surface)] border-b border-[var(--border)] px-4 sm:px-8 py-3">
        <div className="max-w-7xl mx-auto flex items-center justify-between gap-4">
          {/* Logo & Brand */}
          <div
            onClick={handleClear}
            className="flex items-center gap-2.5 cursor-pointer select-none group flex-shrink-0"
          >
            <div className="w-8 h-8 rounded-lg bg-[var(--surface-raised)] border border-[var(--border-color)] flex items-center justify-center text-[var(--text-primary)] group-hover:border-[var(--accent-blue)] transition-colors">
              <Camera className="w-4 h-4 text-[var(--accent-blue)]" />
            </div>
            <div className="flex flex-col">
              <div className="flex items-center gap-1.5">
                <span className="font-semibold text-sm sm:text-base tracking-tight text-[var(--text-primary)]">
                  ClipSearch
                </span>
                <span className="hidden sm:inline-block px-1.5 py-0.2 rounded text-[10px] font-mono font-medium bg-blue-50 text-[var(--accent-blue)] border border-blue-200">
                  10K+ Library
                </span>
              </div>
            </div>
          </div>

          {/* Active Query Header Search Bar */}
          {hasActiveQuery && (
            <div className="flex-1 max-w-xl mx-2 sm:mx-6">
              <SearchBar
                value={inputValue}
                onChange={setInputValue}
                onSubmit={handleSearchSubmit}
                onClear={handleClear}
                size="md"
              />
            </div>
          )}

          {/* Right Controls: Add Images Button & Index Status */}
          <div className="flex items-center gap-2 flex-shrink-0">
            <button
              type="button"
              onClick={() => setIsUploadModalOpen(true)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-gray-300 bg-white text-xs font-medium text-gray-700 hover:bg-gray-50 hover:text-gray-900 transition-colors shadow-xs cursor-pointer"
              title="Upload image files or select a folder to index"
            >
              <Plus className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Add Images</span>
            </button>
            <IndexStatusPill devMode={isDevMode} />
          </div>
        </div>
      </header>

      {/* Main Workspace Area */}
      <main className="flex-1 w-full max-w-7xl mx-auto px-4 sm:px-8 py-6 flex flex-col">
        {/* Landing State Workspace */}
        {!hasActiveQuery && (
          <div className="my-auto py-8 sm:py-12 flex flex-col items-center max-w-3xl mx-auto w-full">
            {/* Direct, Honest Headline */}
            <div className="text-center mb-6">
              <h1 className="text-2xl sm:text-3xl font-semibold tracking-tight text-[var(--text-primary)] mb-2">
                Local Image & Visual Search
              </h1>
              <p className="text-sm text-[var(--text-secondary)] max-w-lg mx-auto leading-relaxed">
                Search over 10,000 local photographs, scenes, objects, and visual assets by natural language description.
              </p>
            </div>

            {/* Prominent Command Search Bar */}
            <div className="w-full mb-3">
              <SearchBar
                value={inputValue}
                onChange={setInputValue}
                onSubmit={handleSearchSubmit}
                onClear={handleClear}
                autoFocus={true}
                size="lg"
                placeholder="(e.g., 'sunset over ocean', 'pink lotus in water', or 'people playing soccer')"
              />
            </div>

            {/* In-place Filter Bar */}
            <div className="w-full mb-8">
              <FilterBar
                filters={filters}
                onChange={handleFiltersChange}
              />
            </div>

            {/* Quick Browse & Upload Buttons */}
            <div className="w-full flex flex-wrap items-center justify-center gap-2 mb-8">
              <span className="text-xs text-[var(--text-dim)] font-medium mr-1 select-none">
                Browse collections:
              </span>
              <button
                type="button"
                onClick={() => handleSearchSubmit('landscape')}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-[var(--bg-card)] border border-[var(--border-color)] text-[var(--text-primary)] hover:border-[var(--accent-blue)] hover:text-[var(--accent-blue)] transition-all shadow-xs cursor-pointer"
              >
                <FolderOpen className="w-3.5 h-3.5 text-[var(--text-secondary)]" />
                <span>Landscapes</span>
              </button>
              <button
                type="button"
                onClick={() => handleSearchSubmit('nature')}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-[var(--bg-card)] border border-[var(--border-color)] text-[var(--text-primary)] hover:border-[var(--accent-blue)] hover:text-[var(--accent-blue)] transition-all shadow-xs cursor-pointer"
              >
                <Camera className="w-3.5 h-3.5 text-[var(--text-secondary)]" />
                <span>Nature & Flowers</span>
              </button>
              <button
                type="button"
                onClick={() => handleSearchSubmit('city')}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-[var(--bg-card)] border border-[var(--border-color)] text-[var(--text-primary)] hover:border-[var(--accent-blue)] hover:text-[var(--accent-blue)] transition-all shadow-xs cursor-pointer"
              >
                <Terminal className="w-3.5 h-3.5 text-[var(--text-secondary)]" />
                <span>City & Architecture</span>
              </button>
              <button
                type="button"
                onClick={() => setIsUploadModalOpen(true)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-[var(--bg-card)] border border-[var(--border-color)] text-[var(--text-primary)] hover:border-[var(--accent-blue)] hover:text-[var(--accent-blue)] transition-all shadow-xs cursor-pointer"
              >
                <Upload className="w-3.5 h-3.5 text-[var(--accent-blue)]" />
                <span>Upload / Select Folder</span>
              </button>
            </div>

            {/* Categorized Discovery Cards */}
            <div className="w-full grid grid-cols-1 sm:grid-cols-2 gap-3.5 mb-8">
              {SEARCH_CATEGORIES.map((cat) => (
                <div
                  key={cat.name}
                  className="keyword-card"
                >
                  <div className="flex items-center gap-2 mb-2.5">
                    {getCategoryIcon(cat.icon)}
                    <h3 className="text-xs font-semibold text-[var(--text-secondary)] uppercase tracking-wider">
                      {cat.name}
                    </h3>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {cat.queries.map((q) => (
                      <button
                        key={q}
                        type="button"
                        onClick={() => handleSearchSubmit(q)}
                        className="keyword-tag"
                      >
                        {q}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>

            {/* Popular Query Chips */}
            <div className="w-full text-center">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-[var(--text-dim)] mb-2.5">
                Suggested searches
              </p>
              <div className="flex flex-wrap justify-center gap-1.5">
                {EXAMPLE_QUERIES.map((example) => (
                  <button
                    key={example}
                    type="button"
                    onClick={() => handleSearchSubmit(example)}
                    className="inline-flex items-center gap-1 px-3 py-1.5 rounded-full text-xs font-medium bg-[var(--bg-card)] border border-[var(--border-color)] text-[var(--text-secondary)] hover:text-[var(--accent-blue)] hover:border-[var(--accent-blue)] hover:bg-blue-50/40 transition-all shadow-xs cursor-pointer"
                  >
                    <span>"{example}"</span>
                    <ArrowRight className="w-2.5 h-2.5 text-[var(--text-dim)]" />
                  </button>
                ))}
              </div>
            </div>

            {/* Empty Library Notice (if 0 images indexed) */}
            {isLibraryEmpty && <EmptyLibrary />}
          </div>
        )}

        {/* Results View */}
        {hasActiveQuery && (
          <div className="w-full space-y-3.5 mb-6">
            {/* Secondary Toolbar: Filters & Metrics */}
            <div className="w-full flex flex-col gap-2.5">
              <FilterBar
                filters={filters}
                onChange={handleFiltersChange}
                resultCount={results.length}
              />

              <div className="flex flex-wrap items-center justify-between gap-2 px-1">
                <ResultMeta
                  count={results.length}
                  tookMs={searchData?.took_ms ?? 0}
                  modelId={searchData?.model_id}
                  devMode={isDevMode}
                  viewMode={viewMode}
                  onViewModeChange={handleViewModeChange}
                />

                {Object.keys(feedbackMap).length > 0 && (
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={handleExportFeedback}
                      className="px-2.5 py-1 rounded-lg text-xs font-medium bg-[var(--surface-raised)] border border-[var(--border)] text-[var(--text)] hover:bg-gray-200 transition-all flex items-center gap-1.5 shadow-xs cursor-pointer"
                      title="Export relevance feedback pairs to evaluation benchmark"
                    >
                      <ThumbsUp className="w-3 h-3 text-[var(--success)]" />
                      <span>Export Feedback ({Object.keys(feedbackMap).length})</span>
                    </button>
                    {exportStatus && (
                      <span className="text-xs font-medium text-[var(--success)]">
                        {exportStatus}
                      </span>
                    )}
                  </div>
                )}
              </div>
            </div>

            {/* Error Banner */}
            {isError && (
              <ErrorBanner
                message={error?.message || 'Failed to fetch search results from server'}
                onRetry={() => refetch()}
              />
            )}

            {/* No Results Fallback */}
            {!isSearchLoading && !isError && results.length === 0 && (
              <NoResults
                query={activeQuery}
                onClearFilters={() => handleFiltersChange({})}
                hasFilters={!!(filters.folder || filters.orientation || filters.min_width)}
              />
            )}

            {/* Result Grid with View Mode Support */}
            <ResultGrid
              results={results}
              onOpen={(idx) => setLightboxIndex(idx)}
              onFindSimilar={handleFindSimilar}
              onFeedback={handleFeedback}
              feedbackMap={feedbackMap}
              isLoading={isSearchLoading}
              isPreviousData={isPlaceholderData}
              devMode={isDevMode}
              viewMode={viewMode}
            />
          </div>
        )}
      </main>

      {/* Lightbox Modal */}
      {lightboxIndex !== null && (
        <Lightbox
          items={results}
          currentIndex={lightboxIndex}
          onClose={() => setLightboxIndex(null)}
          onNavigate={(newIdx) => setLightboxIndex(newIdx)}
          onFindSimilar={handleFindSimilar}
          onFeedback={handleFeedback}
          rating={results[lightboxIndex] ? feedbackMap[results[lightboxIndex].id] || 0 : 0}
          devMode={isDevMode}
        />
      )}

      {/* Upload Modal */}
      <UploadModal
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
      />
    </div>
  );
};
