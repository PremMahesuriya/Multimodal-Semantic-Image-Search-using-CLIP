import React, { useState } from 'react';
import { ThumbsUp, ThumbsDown, Layers, FileText, ExternalLink } from 'lucide-react';
import type { SearchResultItem } from '../api/types';

export type ViewMode = 'comfortable' | 'compact' | 'list';

interface ImageCardProps {
  item: SearchResultItem;
  onClick: () => void;
  onFindSimilar?: (id: number) => void;
  onFeedback?: (id: number, rating: number) => void;
  rating?: number;
  devMode?: boolean;
  viewMode?: ViewMode;
}

export const ImageCard: React.FC<ImageCardProps> = ({
  item,
  onClick,
  onFindSimilar,
  onFeedback,
  rating = 0,
  devMode,
  viewMode = 'comfortable',
}) => {
  const [imageLoaded, setImageLoaded] = useState(false);
  const matchPercent = Math.min(99, Math.max(1, Math.round(item.score * 100)));

  // List View (Horizontal row)
  if (viewMode === 'list') {
    return (
      <div
        onClick={onClick}
        className="group flex items-center justify-between gap-4 p-2.5 rounded-xl border border-[var(--border)] bg-[var(--surface)] hover:bg-[var(--surface-raised)] transition-all cursor-pointer shadow-xs select-none"
      >
        <div className="flex items-center gap-3.5 min-w-0">
          <div className="w-16 h-16 rounded-lg overflow-hidden bg-[var(--surface-raised)] border border-[var(--border)] flex-shrink-0 relative">
            <img
              src={item.thumb_url}
              alt={item.filename}
              loading="lazy"
              className="w-full h-full object-cover group-hover:scale-103 transition-transform duration-150"
            />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <p className="text-sm font-medium text-[var(--text)] truncate">{item.filename}</p>
              {item.match_type === 'exact_text' && (
                <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-medium bg-[var(--badge-bg)] text-[var(--badge-text)] border border-[var(--badge-border)]">
                  <FileText className="w-2.5 h-2.5 text-gray-500" /> Text Match
                </span>
              )}
              {item.match_type === 'hybrid' && (
                <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-medium bg-[var(--badge-bg)] text-[var(--badge-text)] border border-[var(--badge-border)]">
                  Hybrid
                </span>
              )}
            </div>
            <p className="text-xs text-[var(--text-muted)] mt-0.5">
              {item.width} × {item.height} px
              {item.folder ? ` · Folder: ${item.folder}` : ''}
              {devMode && (
                <span className="ml-2 font-mono text-gray-800 font-medium">
                  {matchPercent}% ({item.score.toFixed(3)})
                </span>
              )}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 flex-shrink-0" onClick={(e) => e.stopPropagation()}>
          {onFeedback && (
            <div className="flex items-center bg-[var(--surface-raised)] rounded-lg p-0.5 border border-[var(--border)]">
              <button
                type="button"
                onClick={() => onFeedback(item.id, rating === 1 ? 0 : 1)}
                className={`p-1.5 rounded-md transition-colors ${
                  rating === 1 ? 'text-[var(--success)] bg-[var(--success-subtle)]' : 'text-gray-500 hover:text-[var(--text)]'
                }`}
                title="Mark as relevant"
              >
                <ThumbsUp className="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                onClick={() => onFeedback(item.id, rating === -1 ? 0 : -1)}
                className={`p-1.5 rounded-md transition-colors ${
                  rating === -1 ? 'text-[var(--danger)] bg-[var(--danger-subtle)]' : 'text-gray-500 hover:text-[var(--text)]'
                }`}
                title="Mark as not relevant"
              >
                <ThumbsDown className="w-3.5 h-3.5" />
              </button>
            </div>
          )}

          {onFindSimilar && (
            <button
              type="button"
              onClick={() => onFindSimilar(item.id)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[var(--border)] bg-[var(--surface)] hover:bg-[var(--surface-raised)] text-xs font-medium text-[var(--text)] transition-colors shadow-xs"
              title="Find visually similar images"
            >
              <Layers className="w-3.5 h-3.5 text-gray-600" />
              <span>Similar</span>
            </button>
          )}

          <a
            href={item.file_url}
            target="_blank"
            rel="noopener noreferrer"
            className="p-1.5 rounded-lg text-gray-500 hover:text-[var(--text)] hover:bg-[var(--surface-raised)] transition-colors"
            title="Open original image"
          >
            <ExternalLink className="w-4 h-4" />
          </a>
        </div>
      </div>
    );
  }

  // Compact Mode (Dense square grid)
  if (viewMode === 'compact') {
    return (
      <div
        onClick={onClick}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            onClick();
          }
        }}
        aria-label={`View ${item.filename}`}
        className="group relative aspect-square w-full overflow-hidden rounded-lg border border-[var(--border)] bg-[var(--surface)] text-left cursor-pointer focus:outline-none focus:ring-2 focus:ring-gray-400 transition-all hover:border-gray-400 shadow-xs select-none"
      >
        <img
          src={item.thumb_url}
          alt={item.filename}
          loading="lazy"
          decoding="async"
          onLoad={() => setImageLoaded(true)}
          className={`w-full h-full object-cover transition-opacity duration-150 ${
            imageLoaded ? 'opacity-100' : 'opacity-0'
          }`}
        />

        {/* Clean matte hover badge */}
        <div className="absolute inset-x-1 bottom-1 px-2 py-1 bg-white/95 rounded border border-gray-200 text-gray-800 text-[10px] opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-between shadow-xs">
          <span className="truncate max-w-[70%] font-medium">{item.filename}</span>
          {devMode && (
            <span className="font-mono text-gray-600 font-semibold">
              {matchPercent}%
            </span>
          )}
        </div>
      </div>
    );
  }

  // Comfortable Mode (Default standard clean gallery card)
  const rawRatio = item.width > 0 && item.height > 0 ? item.width / item.height : 1.0;
  const clampedRatio = Math.max(0.75, Math.min(1.77, rawRatio));

  return (
    <div
      onClick={onClick}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          onClick();
        }
      }}
      aria-label={`View ${item.filename}`}
      className="group relative flex flex-col w-full overflow-hidden rounded-xl border border-[var(--border-color)] bg-[var(--bg-card)] text-left cursor-pointer focus:outline-none focus:ring-2 focus:ring-[var(--accent-blue-ring)] transition-all hover:border-[var(--accent-blue)] hover:shadow-card select-none"
    >
      {/* Image Preview Container (Zero dark gradient overlay!) */}
      <div
        className="relative w-full overflow-hidden bg-[var(--surface-raised)]"
        style={{ aspectRatio: `${clampedRatio}` }}
      >
        <img
          src={item.thumb_url}
          alt={item.filename}
          loading="lazy"
          decoding="async"
          onLoad={() => setImageLoaded(true)}
          className={`w-full h-full object-cover transition-opacity duration-150 ${
            imageLoaded ? 'opacity-100' : 'opacity-0'
          }`}
        />

        {/* Clean Matte Top Badges */}
        <div className="absolute top-2 left-2 flex items-center gap-1.5 pointer-events-none">
          {item.match_type === 'exact_text' && (
            <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-md text-[10px] font-medium bg-white/95 text-[var(--text-primary)] border border-[var(--border-color)] shadow-xs">
              <FileText className="w-2.5 h-2.5 text-[var(--accent-blue)]" /> Text Match
            </span>
          )}
          {item.match_type === 'hybrid' && (
            <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-md text-[10px] font-medium bg-white/95 text-[var(--text-primary)] border border-[var(--border-color)] shadow-xs">
              Hybrid
            </span>
          )}
        </div>

        {/* Top Right: Rating / Dev Score Indicator */}
        <div className="absolute top-2 right-2 flex items-center gap-1 pointer-events-none">
          {rating === 1 && (
            <span className="p-1 rounded-md bg-[var(--success-green)] text-white shadow-xs">
              <ThumbsUp className="w-2.5 h-2.5" />
            </span>
          )}
          {rating === -1 && (
            <span className="p-1 rounded-md bg-[var(--danger)] text-white shadow-xs">
              <ThumbsDown className="w-2.5 h-2.5" />
            </span>
          )}
          {devMode && (
            <span className="px-1.5 py-0.5 rounded-md bg-white/95 text-[var(--text-primary)] font-mono text-[10px] font-medium border border-[var(--border-color)] shadow-xs">
              {matchPercent}%
            </span>
          )}
        </div>

        {/* Clean Matte Action Overlay on Hover */}
        <div
          className="absolute inset-x-2 bottom-2 p-1.5 bg-white/95 rounded-lg border border-[var(--border-color)] shadow-xs opacity-0 group-hover:opacity-100 transition-opacity duration-150 flex items-center justify-between"
          onClick={(e) => e.stopPropagation()}
        >
          {onFindSimilar && (
            <button
              type="button"
              onClick={() => onFindSimilar(item.id)}
              className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-[var(--surface-raised)] hover:bg-[var(--accent-blue)] hover:text-white text-[var(--text-primary)] text-[11px] font-medium transition-colors"
              title="Find visually similar images"
            >
              <Layers className="w-3 h-3 text-[var(--text-secondary)] group-hover/btn:text-white" />
              <span>Similar</span>
            </button>
          )}

          {onFeedback && (
            <div className="flex items-center gap-0.5 ml-auto">
              <button
                type="button"
                onClick={() => onFeedback(item.id, rating === 1 ? 0 : 1)}
                className={`p-1 rounded transition-colors ${
                  rating === 1 ? 'text-[var(--success-green)] bg-green-50' : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
                }`}
                title="Mark relevant"
              >
                <ThumbsUp className="w-3 h-3" />
              </button>
              <button
                type="button"
                onClick={() => onFeedback(item.id, rating === -1 ? 0 : -1)}
                className={`p-1 rounded transition-colors ${
                  rating === -1 ? 'text-[var(--danger)] bg-red-50' : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
                }`}
                title="Mark not relevant"
              >
                <ThumbsDown className="w-3 h-3" />
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Card Footer with clean metadata */}
      <div className="px-3 py-2 border-t border-[var(--border-color)] bg-[var(--bg-card)]">
        <p className="text-xs font-medium text-[var(--text-primary)] truncate" title={item.filename}>
          {item.filename}
        </p>
        <div className="flex items-center justify-between mt-0.5 text-[11px] text-[var(--text-secondary)]">
          <span>{item.width} × {item.height}</span>
          {item.folder && (
            <span className="capitalize text-[var(--text-dim)] truncate max-w-[100px]">
              {item.folder}
            </span>
          )}
        </div>
      </div>
    </div>
  );
};
