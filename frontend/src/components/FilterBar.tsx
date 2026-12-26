import React from 'react';
import { RectangleHorizontal, RectangleVertical, Square, X } from 'lucide-react';
import type { SearchFilters } from '../api/types';
import { useFolders } from '../hooks/useSearch';
import { collectionName, hasActiveFilters } from '../lib/format';

interface FilterBarProps {
  filters: SearchFilters;
  onChange: (newFilters: SearchFilters) => void;
}

const ORIENTATIONS = [
  { id: undefined, label: 'Any shape', icon: null },
  { id: 'landscape', label: 'Landscape', icon: RectangleHorizontal },
  { id: 'portrait', label: 'Portrait', icon: RectangleVertical },
  { id: 'square', label: 'Square', icon: Square },
] as const;

const LARGE = { min_width: 1000, min_height: 720 };

export const FilterBar: React.FC<FilterBarProps> = ({ filters, onChange }) => {
  const { data: folders = [] } = useFolders();
  const total = folders.reduce((sum, folder) => sum + folder.count, 0);
  const isLarge = !!filters.min_width;

  return (
    <div className="flex flex-wrap items-center gap-2.5">
      <select
        aria-label="Collection"
        value={filters.folder ?? ''}
        onChange={(e) => onChange({ ...filters, folder: e.target.value || undefined })}
        className="btn min-w-0 pr-2 max-sm:flex-1"
      >
        <option value="">All collections ({total.toLocaleString()})</option>
        {folders.map((folder) => (
          <option key={folder.name} value={folder.name}>
            {collectionName(folder.name)} ({folder.count.toLocaleString()})
          </option>
        ))}
      </select>

      <div role="group" aria-label="Photo shape" className="segments max-sm:order-last">
        {ORIENTATIONS.map(({ id, label, icon: Icon }) => (
          <button
            key={label}
            type="button"
            aria-pressed={filters.orientation === id}
            aria-label={label}
            title={label}
            onClick={() => onChange({ ...filters, orientation: id })}
          >
            {Icon && <Icon aria-hidden className="size-4" />}
            <span className={Icon ? 'hidden lg:inline' : ''}>{label}</span>
          </button>
        ))}
      </div>

      <label className="btn has-checked:border-ink" title={`At least ${LARGE.min_width} × ${LARGE.min_height} pixels`}>
        <input
          type="checkbox"
          checked={isLarge}
          onChange={() =>
            onChange({ ...filters, min_width: undefined, min_height: undefined, ...(isLarge ? {} : LARGE) })
          }
          className="size-4 accent-ink"
        />
        Large photos
      </label>

      {hasActiveFilters(filters) && (
        <button
          type="button"
          onClick={() => onChange({})}
          className="inline-flex min-h-10 items-center gap-1 px-2 text-sm text-ink-soft underline underline-offset-4 hover:text-ink"
        >
          <X aria-hidden className="size-4" />
          Clear filters
        </button>
      )}
    </div>
  );
};
