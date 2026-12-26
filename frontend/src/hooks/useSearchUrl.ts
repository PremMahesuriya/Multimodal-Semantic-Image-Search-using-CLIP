import { useCallback, useEffect, useMemo, useState } from 'react';
import type { SearchFilters } from '../api/types';

const ORIENTATIONS = ['landscape', 'portrait', 'square'] as const;

function positiveInt(value: string | null): number | undefined {
  const parsed = parseInt(value ?? '', 10);
  return parsed > 0 ? parsed : undefined;
}

/** The URL is the only source of truth for the query and filters, so links and Back just work. */
export function useSearchUrl() {
  const [params, setParams] = useState(() => new URLSearchParams(window.location.search));

  useEffect(() => {
    const syncFromUrl = () => setParams(new URLSearchParams(window.location.search));
    window.addEventListener('popstate', syncFromUrl);
    return () => window.removeEventListener('popstate', syncFromUrl);
  }, []);

  const query = (params.get('q') ?? '').trim();
  const filters = useMemo<SearchFilters>(
    () => ({
      folder: params.get('folder') || undefined,
      orientation: ORIENTATIONS.find((o) => o === params.get('orientation')),
      min_width: positiveInt(params.get('min_width')),
      min_height: positiveInt(params.get('min_height')),
    }),
    [params]
  );

  const navigate = useCallback((newQuery: string, newFilters: SearchFilters = {}) => {
    const next = new URLSearchParams();
    if (new URLSearchParams(window.location.search).get('dev') === '1') next.set('dev', '1');
    if (newQuery.trim()) next.set('q', newQuery.trim());
    for (const [key, value] of Object.entries(newFilters)) {
      if (value) next.set(key, String(value));
    }
    const search = next.toString();
    window.history.pushState(null, '', window.location.pathname + (search ? `?${search}` : ''));
    setParams(next);
  }, []);

  return { query, filters, isDevMode: params.get('dev') === '1', navigate };
}
