import { useQuery, keepPreviousData } from '@tanstack/react-query';
import { api } from '../api/client';
import type { SearchResponse, SearchFilters } from '../api/types';

export function useSearch(query: string, k: number = 24, filters?: SearchFilters) {
  const trimmed = query.trim();
  const isSimilar = trimmed.startsWith('similar:');
  const similarId = isSimilar ? parseInt(trimmed.replace('similar:', '').trim(), 10) : null;

  return useQuery<SearchResponse, Error>({
    queryKey: ['search', trimmed, k, filters],
    queryFn: ({ signal }) => {
      if (isSimilar && similarId && !isNaN(similarId)) {
        return api.searchSimilar(similarId, k, false, filters, signal);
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
    refetchInterval: 60 * 1000,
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

