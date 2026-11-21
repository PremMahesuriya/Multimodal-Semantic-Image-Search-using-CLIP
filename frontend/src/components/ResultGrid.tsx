import React from 'react';
import type { SearchResultItem } from '../api/types';
import { ImageCard, type ViewMode } from './ImageCard';

interface ResultGridProps {
  results: SearchResultItem[];
  onOpen: (index: number) => void;
  onFindSimilar?: (id: number) => void;
  onFeedback?: (id: number, rating: number) => void;
  feedbackMap?: Record<number, number>;
  isLoading?: boolean;
  isPreviousData?: boolean;
  devMode?: boolean;
  viewMode?: ViewMode;
}

export const ResultGrid: React.FC<ResultGridProps> = ({
  results,
  onOpen,
  onFindSimilar,
  onFeedback,
  feedbackMap = {},
  isLoading,
  isPreviousData,
  devMode,
  viewMode = 'comfortable',
}) => {
  if (isLoading && results.length === 0) {
    if (viewMode === 'list') {
      return (
        <div className="flex flex-col gap-2.5 w-full">
          {Array.from({ length: 6 }).map((_, i) => (
            <div
              key={i}
              className="w-full h-20 rounded-xl bg-[var(--surface-raised)] border border-[var(--border)] animate-pulse"
            />
          ))}
        </div>
      );
    }

    const gridClass =
      viewMode === 'compact'
        ? 'grid grid-cols-3 sm:grid-cols-4 md:grid-cols-6 lg:grid-cols-8 gap-2.5 w-full'
        : 'grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-3.5 w-full';

    return (
      <div className={gridClass}>
        {Array.from({ length: 12 }).map((_, i) => (
          <div
            key={i}
            className="w-full aspect-[4/3] rounded-xl bg-[var(--surface-raised)] border border-[var(--border)] animate-pulse"
          />
        ))}
      </div>
    );
  }

  if (viewMode === 'list') {
    return (
      <div
        className={`flex flex-col gap-2.5 w-full transition-opacity duration-150 ${
          isPreviousData ? 'opacity-50' : 'opacity-100'
        }`}
      >
        {results.map((item, index) => (
          <ImageCard
            key={item.id}
            item={item}
            onClick={() => onOpen(index)}
            onFindSimilar={onFindSimilar}
            onFeedback={onFeedback}
            rating={feedbackMap[item.id] || 0}
            devMode={devMode}
            viewMode="list"
          />
        ))}
      </div>
    );
  }

  const containerClass =
    viewMode === 'compact'
      ? 'grid grid-cols-3 sm:grid-cols-4 md:grid-cols-6 lg:grid-cols-8 gap-2 w-full'
      : 'grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-3.5 w-full';

  return (
    <div
      className={`${containerClass} transition-opacity duration-150 ${
        isPreviousData ? 'opacity-50' : 'opacity-100'
      }`}
    >
      {results.map((item, index) => (
        <ImageCard
          key={item.id}
          item={item}
          onClick={() => onOpen(index)}
          onFindSimilar={onFindSimilar}
          onFeedback={onFeedback}
          rating={feedbackMap[item.id] || 0}
          devMode={devMode}
          viewMode={viewMode}
        />
      ))}
    </div>
  );
};
