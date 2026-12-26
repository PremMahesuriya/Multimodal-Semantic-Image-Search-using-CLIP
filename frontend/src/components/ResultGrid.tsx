import React from 'react';
import type { SearchResultItem } from '../api/types';
import { ImageCard, type ViewMode } from './ImageCard';

interface ResultGridProps {
  results: SearchResultItem[];
  ratings: Record<string, number>;
  viewMode: ViewMode;
  isLoading: boolean;
  /** True while older results stay on screen until new ones arrive. */
  isStale: boolean;
  devMode?: boolean;
  onOpen: (index: number) => void;
  onFindSimilar: (id: number) => void;
  onFeedback?: (id: number, rating: number) => void;
}

const SKELETON_RATIOS = [1.5, 0.75, 1.33, 1.5, 1, 1.5, 1.33, 0.75, 1.5, 1.33, 1.5, 1];

export const ResultGrid: React.FC<ResultGridProps> = ({
  results,
  ratings,
  viewMode,
  isLoading,
  isStale,
  devMode,
  onOpen,
  onFindSimilar,
  onFeedback,
}) => {
  if (isLoading) {
    return (
      <div aria-hidden className="sheet animate-pulse" data-view={viewMode}>
        {SKELETON_RATIOS.map((ratio, i) => (
          <div key={i} className="frame" style={{ '--ratio': ratio } as React.CSSProperties}>
            <div className="frame-photo" />
          </div>
        ))}
      </div>
    );
  }

  return (
    <ol
      data-view={viewMode}
      aria-busy={isStale}
      className={`transition-opacity duration-150 ${viewMode === 'list' ? 'border-t border-line' : 'sheet'} ${
        isStale ? 'opacity-50' : ''
      }`}
    >
      {results.map((item, index) => (
        <ImageCard
          key={item.id}
          item={item}
          rank={index + 1}
          rating={ratings[item.id] ?? 0}
          viewMode={viewMode}
          devMode={devMode}
          onOpen={() => onOpen(index)}
          onFindSimilar={onFindSimilar}
          onFeedback={onFeedback}
        />
      ))}
    </ol>
  );
};
