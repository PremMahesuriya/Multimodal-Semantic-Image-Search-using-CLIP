import React from 'react';
import { LayoutGrid, Grid3X3, List, Cpu } from 'lucide-react';
import type { ViewMode } from './ImageCard';

interface ResultMetaProps {
  count: number;
  tookMs: number;
  modelId?: string;
  devMode?: boolean;
  viewMode?: ViewMode;
  onViewModeChange?: (mode: ViewMode) => void;
}

export const ResultMeta: React.FC<ResultMetaProps> = ({
  count,
  tookMs,
  modelId,
  devMode,
  viewMode = 'comfortable',
  onViewModeChange,
}) => {
  return (
    <div
      aria-live="polite"
      className="w-full flex items-center justify-between text-xs text-gray-500 py-1.5 select-none"
    >
      <div className="flex items-center gap-2">
        <span>
          <strong className="font-semibold text-gray-900">{count.toLocaleString()}</strong>{' '}
          {count === 1 ? 'match' : 'matches'}
        </span>
        <span className="text-gray-300">·</span>
        <span className="font-mono text-[11px] text-gray-400">{tookMs}ms</span>

        {devMode && modelId && (
          <span className="hidden sm:inline-flex items-center gap-1 font-mono text-[11px] bg-gray-50 text-gray-600 px-2 py-0.5 rounded border border-gray-200 ml-1">
            <Cpu className="w-3 h-3 text-gray-400" />
            {modelId}
          </span>
        )}
      </div>

      {onViewModeChange && (
        <div className="flex items-center p-0.5 rounded-lg bg-[var(--bg-card)] border border-[var(--border-color)] shadow-xs">
          <button
            type="button"
            onClick={() => onViewModeChange('comfortable')}
            className={`p-1 rounded-md transition-all cursor-pointer ${
              viewMode === 'comfortable'
                ? 'bg-[var(--accent-blue)] text-white shadow-xs'
                : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-raised)]'
            }`}
            title="Gallery Grid (1)"
          >
            <LayoutGrid className="w-3.5 h-3.5" />
          </button>
          <button
            type="button"
            onClick={() => onViewModeChange('compact')}
            className={`p-1 rounded-md transition-all cursor-pointer ${
              viewMode === 'compact'
                ? 'bg-[var(--accent-blue)] text-white shadow-xs'
                : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-raised)]'
            }`}
            title="Compact Tiles (2)"
          >
            <Grid3X3 className="w-3.5 h-3.5" />
          </button>
          <button
            type="button"
            onClick={() => onViewModeChange('list')}
            className={`p-1 rounded-md transition-all cursor-pointer ${
              viewMode === 'list'
                ? 'bg-[var(--accent-blue)] text-white shadow-xs'
                : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-raised)]'
            }`}
            title="List Details (3)"
          >
            <List className="w-3.5 h-3.5" />
          </button>
        </div>
      )}
    </div>
  );
};
