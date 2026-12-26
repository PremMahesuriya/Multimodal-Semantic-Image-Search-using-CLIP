import React from 'react';
import { Grid3X3, LayoutGrid, List } from 'lucide-react';
import type { ViewMode } from './ImageCard';

interface ResultMetaProps {
  count: number;
  tookMs?: number;
  modelId?: string;
  devMode?: boolean;
  viewMode: ViewMode;
  onViewModeChange: (mode: ViewMode) => void;
}

const VIEWS = [
  { id: 'comfortable', label: 'Large photos (1)', icon: LayoutGrid },
  { id: 'compact', label: 'Small photos (2)', icon: Grid3X3 },
  { id: 'list', label: 'List (3)', icon: List },
] as const;

export const ResultMeta: React.FC<ResultMetaProps> = ({
  count,
  tookMs,
  modelId,
  devMode,
  viewMode,
  onViewModeChange,
}) => (
  <div className="flex items-center justify-between gap-4 max-sm:w-full">
    <p aria-live="polite" className="text-sm text-ink-soft tabular-nums">
      {count > 0 && `${count === 1 ? '1 photo' : `${count} closest photos`}`}
      {count > 0 && tookMs !== undefined && ` in ${tookMs} ms`}
      {devMode && modelId && ` (${modelId})`}
    </p>
    <div role="group" aria-label="View" className="segments">
      {VIEWS.map(({ id, label, icon: Icon }) => (
        <button
          key={id}
          type="button"
          aria-pressed={viewMode === id}
          aria-label={label}
          title={label}
          onClick={() => onViewModeChange(id)}
        >
          <Icon aria-hidden className="size-4" />
        </button>
      ))}
    </div>
  </div>
);
