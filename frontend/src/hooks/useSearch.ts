import { useQuery, keepPreviousData } from '@tanstack/react-query';
import { api } from '../api/client';
import type { SearchResponse, SearchFilters } from '../api/types';

/** Returns the image id of a `similar:<id>` query, or null for an ordinary text query. */
export function similarImageId(query: string): number | null {
  const match = /^similar:\s*(\d+)$/.exec(query.trim());
  return match ? Number(match[1]) : null;
}

export function useSearch(
  query: string,
  k: number = 24,
  filters?: SearchFilters,
  hideDuplicates: boolean = false
) {
  const trimmed = query.trim();
  const similarId = similarImageId(trimmed);

  return useQuery<SearchResponse, Error>({
    queryKey: ['search', trimmed, k, filters, hideDuplicates],
    queryFn: ({ signal }) => {
      if (similarId !== null) {
        return api.searchSimilar(similarId, k, hideDuplicates, filters, signal);
      }
      return api.search(trimmed, k, filters, signal);
    },
    enabled: trimmed.length > 0 && trimmed.length <= 300,
    staleTime: 5 * 60 * 1000,
    placeholderData: keepPreviousData,
    retry: 1,
  });
}

export function useHealth() {
  return useQuery({
    queryKey: ['health'],
    queryFn: ({ signal }) => api.getHealth(signal),
    staleTime: 30 * 1000,
    // The model takes several seconds to load, so check often until the backend answers
    refetchInterval: (query) => (query.state.status === 'error' ? 3000 : 60 * 1000),
  });
}

export function useFolders() {
  return useQuery({
    queryKey: ['folders'],
    queryFn: ({ signal }) => api.getFolders(signal),
    staleTime: 60 * 1000,
  });
}

export function useIngestStatus(isPolling: boolean = false) {
  return useQuery({
    queryKey: ['ingest-status'],
    queryFn: ({ signal }) => api.getIngestStatus(signal),
    enabled: isPolling,
    refetchInterval: (query) => {
      const state = query.state.data?.state;
      return state === 'running' ? 1500 : false;
    },
  });
}

