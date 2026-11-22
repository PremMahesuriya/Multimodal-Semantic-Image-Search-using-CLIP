import React from 'react';
import { SlidersHorizontal, RotateCcw, Folder, Image as ImageIcon, Smartphone, Monitor, Square } from 'lucide-react';
import type { SearchFilters } from '../api/types';

interface FilterBarProps {
  filters: SearchFilters;
  onChange: (newFilters: SearchFilters) => void;
  resultCount?: number;
  className?: string;
}

const FOLDERS = [
  { id: '', label: 'All (10K+)' },
  { id: 'coco', label: 'COCO Dataset' },
  { id: 'photos', label: 'Curated Photos' },
  { id: 'nature', label: 'Nature Collection' },
  { id: 'uploads', label: 'Uploads' },
];

const ORIENTATIONS: { id: '' | 'landscape' | 'portrait' | 'square'; label: string; icon: React.FC<{ className?: string }> }[] = [
  { id: '', label: 'Any', icon: ImageIcon },
  { id: 'landscape', label: 'Landscape', icon: Monitor },
  { id: 'portrait', label: 'Portrait', icon: Smartphone },
  { id: 'square', label: 'Square', icon: Square },
];

export const FilterBar: React.FC<FilterBarProps> = ({ filters, onChange, resultCount, className = '' }) => {
  const activeFolder = filters.folder?.toLowerCase() || '';
  const activeOrientation = filters.orientation?.toLowerCase() || '';
  const isHD = !!(filters.min_width && filters.min_width >= 1000);

  const activeCount =
    (activeFolder ? 1 : 0) +
    (activeOrientation ? 1 : 0) +
    (isHD ? 1 : 0);

  const handleFolderChange = (folderId: string) => {
    onChange({
      ...filters,
      folder: folderId ? folderId : undefined,
    });
  };

  const handleOrientationChange = (orient: '' | 'landscape' | 'portrait' | 'square') => {
    onChange({
      ...filters,
      orientation: orient ? orient : undefined,
    });
  };

  const handleToggleHD = () => {
    onChange({
      ...filters,
      min_width: isHD ? undefined : 1000,
      min_height: isHD ? undefined : 720,
    });
  };

  const handleReset = () => {
    onChange({});
  };

  return (
    <div
      className={`w-full flex flex-wrap items-center justify-between gap-2.5 py-1.5 text-xs select-none ${className}`}
    >
      <div className="flex flex-wrap items-center gap-2 sm:gap-3">
        {/* Section Label */}
        <div className="flex items-center gap-1.5 text-[var(--text-secondary)] font-medium pr-1">
          <SlidersHorizontal className="w-3.5 h-3.5 text-[var(--text-dim)]" />
          <span className="hidden sm:inline">Filters</span>
          {activeCount > 0 && (
            <span className="px-1.5 py-0.2 rounded-full bg-[var(--accent-blue)] text-white text-[10px] font-semibold">
              {activeCount}
            </span>
          )}
        </div>

        {/* Collection Segmented Control */}
        <div className="flex items-center p-0.5 rounded-lg bg-[var(--bg-card)] border border-[var(--border-color)] shadow-xs">
          <div className="px-1.5 text-[var(--text-dim)] hidden md:flex items-center">
            <Folder className="w-3 h-3" />
          </div>
          {FOLDERS.map((f) => {
            const isSelected = activeFolder === f.id;
            return (
              <button
                key={f.id}
                type="button"
                onClick={() => handleFolderChange(f.id)}
                className={`px-2.5 py-1 rounded-md transition-all font-medium text-xs cursor-pointer ${
                  isSelected
                    ? 'bg-[var(--accent-blue)] text-white shadow-xs font-semibold'
                    : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-raised)]'
                }`}
              >
                {f.label}
              </button>
            );
          })}
        </div>

        {/* Orientation Segmented Control */}
        <div className="flex items-center p-0.5 rounded-lg bg-[var(--bg-card)] border border-[var(--border-color)] shadow-xs">
          {ORIENTATIONS.map((o) => {
            const Icon = o.icon;
            const isSelected = activeOrientation === o.id;
            return (
              <button
                key={o.id}
                type="button"
                onClick={() => handleOrientationChange(o.id)}
                className={`flex items-center gap-1 px-2.5 py-1 rounded-md transition-all font-medium text-xs cursor-pointer ${
                  isSelected
                    ? 'bg-[var(--accent-blue)] text-white shadow-xs font-semibold'
                    : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-raised)]'
                }`}
                title={o.label}
              >
                <Icon className="w-3 h-3" />
                <span className="hidden lg:inline">{o.label}</span>
              </button>
            );
          })}
        </div>

        {/* HD Resolution Toggle */}
        <button
          type="button"
          onClick={handleToggleHD}
          className={`px-2.5 py-1 rounded-lg border transition-all font-medium text-xs cursor-pointer shadow-xs ${
            isHD
              ? 'bg-[var(--accent-blue)] border-[var(--accent-blue)] text-white font-semibold'
              : 'border-[var(--border-color)] bg-[var(--bg-card)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-raised)]'
          }`}
        >
          HD+ (≥1000px)
        </button>
      </div>

      {/* Right side: Count and Reset button */}
      <div className="flex items-center gap-2.5 ml-auto">
        {typeof resultCount === 'number' && (
          <span className="text-[var(--text-dim)] text-[11px] font-mono">
            {resultCount} {resultCount === 1 ? 'item' : 'items'}
          </span>
        )}
        {activeCount > 0 && (
          <button
            type="button"
            onClick={handleReset}
            className="flex items-center gap-1 px-2 py-1 rounded-md text-[var(--text-secondary)] hover:text-red-700 hover:bg-red-50 transition-colors text-xs font-medium cursor-pointer"
            title="Reset active filters"
          >
            <RotateCcw className="w-3 h-3" />
            <span>Reset</span>
          </button>
        )}
      </div>
    </div>
  );
};
