export interface ErrorDetail {
  code: string;
  message: string;
}

export interface ErrorResponse {
  error: ErrorDetail;
}

export interface HealthResponse {
  status: 'ok';
  model_id: string;
  indexed_images: number;
}

export interface SearchResultItem {
  id: number;
  score: number;
  filename: string;
  width: number;
  height: number;
  thumb_url: string;
  file_url: string;
  match_type?: 'semantic' | 'exact_text' | 'hybrid';
  folder?: string;
}

export interface SearchFilters {
  folder?: string;
  orientation?: 'landscape' | 'portrait' | 'square';
  min_width?: number;
  min_height?: number;
}

export interface FolderInfo {
  name: string;
  count: number;
}

export interface SearchResponse {
  query: string;
  model_id: string;
  took_ms: number;
  results: SearchResultItem[];
}

export interface IngestStatusResponse {
  state: 'idle' | 'running' | 'completed' | 'failed';
  scanned: number;
  embedded: number;
  skipped: number;
  failed: number;
  total: number;
}

export interface FeedbackResponse {
  status: 'ok';
  query: string;
  image_id: number;
  rating: number;
}

export interface FeedbackStatsResponse {
  total: number;
  positive: number;
  negative: number;
  unique_queries: number;
}

export interface FeedbackExportResponse {
  status: 'ok';
  exported_queries: number;
  file_path: string;
}

