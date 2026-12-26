import type { SearchFilters, SearchResultItem } from '../api/types';

export function hasActiveFilters(filters: SearchFilters): boolean {
  return Object.values(filters).some(Boolean);
}

const COLLECTION_NAMES: Record<string, string> = { coco: 'COCO' };

export function collectionName(folder: string): string {
  return COLLECTION_NAMES[folder.toLowerCase()] ?? folder.charAt(0).toUpperCase() + folder.slice(1);
}

/** Says why a photo was returned, without implying certainty the model does not have. */
export function foundBy(item: SearchResultItem): string {
  if (item.match_type === 'exact_text') return 'Text in the photo';
  if (item.match_type === 'hybrid') return 'What it shows, and text in it';
  return 'What it shows';
}

/** Width / height, clamped so panoramas and tall screenshots cannot break the layout. */
export function frameRatio(item: SearchResultItem): number {
  if (item.width <= 0 || item.height <= 0) return 1;
  return Math.max(0.56, Math.min(2.2, item.width / item.height));
}

/** "1 photo", "10,767 photos" */
export function photoCount(count: number): string {
  return `${count.toLocaleString()} ${count === 1 ? 'photo' : 'photos'}`;
}
