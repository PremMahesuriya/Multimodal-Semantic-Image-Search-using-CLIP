import type {
  HealthResponse,
  SearchResponse,
  ErrorResponse,
  IngestStatusResponse,
  SearchFilters,
  FolderInfo,
  FeedbackResponse,
  FeedbackStatsResponse,
  FeedbackExportResponse,
} from './types';

export class ApiError extends Error {
  code: string;
  status: number;

  constructor(message: string, code: string = 'UNKNOWN_ERROR', status: number = 500) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
  }
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let errorCode = 'HTTP_' + res.status;
    let errorMessage = `Server error (${res.status})`;

    try {
      const data: ErrorResponse = await res.json();
      if (data?.error) {
        errorCode = data.error.code || errorCode;
        errorMessage = data.error.message || errorMessage;
      }
    } catch {
      // Non-JSON error payload
    }

    throw new ApiError(errorMessage, errorCode, res.status);
  }

  return res.json() as Promise<T>;
}

export const api = {
  async getHealth(signal?: AbortSignal): Promise<HealthResponse> {
    const res = await fetch('/api/health', { signal });
    return handleResponse<HealthResponse>(res);
  },

  async search(
    query: string,
    k: number = 24,
    filters?: SearchFilters,
    signal?: AbortSignal
  ): Promise<SearchResponse> {
    const params = new URLSearchParams({
      q: query,
      k: k.toString(),
    });

    if (filters?.folder) {
      params.append('folder', filters.folder);
    }
    if (filters?.orientation) {
      params.append('orientation', filters.orientation);
    }
    if (filters?.min_width) {
      params.append('min_width', filters.min_width.toString());
    }
    if (filters?.min_height) {
      params.append('min_height', filters.min_height.toString());
    }

    const res = await fetch(`/api/search?${params.toString()}`, { signal });
    return handleResponse<SearchResponse>(res);
  },

  async getFolders(signal?: AbortSignal): Promise<FolderInfo[]> {
    const res = await fetch('/api/folders', { signal });
    return handleResponse<FolderInfo[]>(res);
  },

  async searchSimilar(
    imageId: number,
    k: number = 24,
    mmr: boolean = false,
    filters?: SearchFilters,
    signal?: AbortSignal
  ): Promise<SearchResponse> {
    const body: Record<string, unknown> = { image_id: imageId, k, mmr };
    if (filters?.folder) body.folder = filters.folder;
    if (filters?.orientation) body.orientation = filters.orientation;
    if (filters?.min_width) body.min_width = filters.min_width;
    if (filters?.min_height) body.min_height = filters.min_height;

    const res = await fetch('/api/search/similar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal,
    });
    return handleResponse<SearchResponse>(res);
  },

  async uploadImages(
    files: File[],
    signal?: AbortSignal
  ): Promise<{ status: string; uploaded: number; skipped: number; images: Array<{ id: number; filename: string; width: number; height: number; thumb_url: string }> }> {
    const formData = new FormData();
    for (const f of files) {
      formData.append('files', f);
    }
    const res = await fetch('/api/upload', {
      method: 'POST',
      body: formData,
      signal,
    });
    return handleResponse(res);
  },

  async triggerIngest(signal?: AbortSignal): Promise<{ job_id: string; state: string }> {
    const res = await fetch('/api/ingest', {
      method: 'POST',
      signal,
    });
    return handleResponse<{ job_id: string; state: string }>(res);
  },

  async getIngestStatus(signal?: AbortSignal): Promise<IngestStatusResponse> {
    const res = await fetch('/api/ingest/status', { signal });
    return handleResponse<IngestStatusResponse>(res);
  },

  async submitFeedback(
    query: string,
    imageId: number,
    rating: number,
    signal?: AbortSignal
  ): Promise<FeedbackResponse> {
    const res = await fetch('/api/feedback', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, image_id: imageId, rating }),
      signal,
    });
    return handleResponse<FeedbackResponse>(res);
  },

  async getQueryFeedback(query: string, signal?: AbortSignal): Promise<Record<string, number>> {
    const params = new URLSearchParams({ query });
    const res = await fetch(`/api/feedback?${params.toString()}`, { signal });
    return handleResponse<Record<string, number>>(res);
  },

  async getFeedbackStats(signal?: AbortSignal): Promise<FeedbackStatsResponse> {
    const res = await fetch('/api/feedback/stats', { signal });
    return handleResponse<FeedbackStatsResponse>(res);
  },

  async exportFeedback(signal?: AbortSignal): Promise<FeedbackExportResponse> {
    const res = await fetch('/api/feedback/export', { method: 'POST', signal });
    return handleResponse<FeedbackExportResponse>(res);
  },
};

