import React from 'react';
import { ExternalLink, Images, ThumbsDown, ThumbsUp } from 'lucide-react';
import type { SearchResultItem } from '../api/types';
import { collectionName, foundBy, frameRatio } from '../lib/format';

export type ViewMode = 'comfortable' | 'compact' | 'list';

interface ImageCardProps {
  item: SearchResultItem;
  rank: number;
  rating: number;
  viewMode: ViewMode;
  devMode?: boolean;
  onOpen: () => void;
  onFindSimilar: (id: number) => void;
  /** Omitted when results do not come from a text query, so there is nothing to rate. */
  onFeedback?: (id: number, rating: number) => void;
}

export const ImageCard: React.FC<ImageCardProps> = ({
  item,
  rank,
  rating,
  viewMode,
  devMode,
  onOpen,
  onFindSimilar,
  onFeedback,
}) => {
  const isList = viewMode === 'list';
  const photo = <img src={item.thumb_url} alt="" loading="lazy" decoding="async" className="develop" />;

  const actions = (
    <>
      <button
        type="button"
        onClick={() => onFindSimilar(item.id)}
        aria-label={`Find photos similar to ${item.filename}`}
        title="Find similar photos"
        className="btn btn-icon"
      >
        <Images aria-hidden className="size-4" />
      </button>
      {onFeedback && (
        <>
          <button
            type="button"
            onClick={() => onFeedback(item.id, rating === 1 ? 0 : 1)}
            aria-pressed={rating === 1}
            aria-label={`${item.filename} is a good match`}
            title="Good match"
            className={`btn btn-icon ${rating === 1 ? 'btn-marker' : ''}`}
          >
            <ThumbsUp aria-hidden className="size-4" />
          </button>
          <button
            type="button"
            onClick={() => onFeedback(item.id, rating === -1 ? 0 : -1)}
            aria-pressed={rating === -1}
            aria-label={`${item.filename} is not a match`}
            title="Not a match"
            className={`btn btn-icon ${rating === -1 ? 'btn-ink' : ''}`}
          >
            <ThumbsDown aria-hidden className="size-4" />
          </button>
        </>
      )}
    </>
  );

  const score = devMode && <span className="tabular-nums"> · {item.score.toFixed(3)}</span>;

  if (isList) {
    return (
      <li className="flex items-center gap-4 border-b border-line py-2.5">
        <span className="type-edge hidden w-6 text-right text-sm text-ink-faint sm:block">{rank}</span>
        <button type="button" onClick={onOpen} className="group flex min-w-0 flex-1 items-center gap-4 text-left">
          <span className="block h-16 w-24 shrink-0 overflow-hidden rounded-[2px] bg-line [&>img]:h-full [&>img]:w-full [&>img]:object-cover">
            {photo}
          </span>
          <span className="min-w-0">
            <span className="block truncate font-semibold underline-offset-4 group-hover:underline">{item.filename}</span>
            <span className="block truncate text-sm text-ink-soft">
              {item.folder && `${collectionName(item.folder)} · `}
              {item.width} × {item.height} · {foundBy(item)}
              {score}
            </span>
          </span>
        </button>
        <span className="hidden gap-1 sm:flex">{actions}</span>
        <a
          href={item.file_url}
          target="_blank"
          rel="noopener noreferrer"
          aria-label={`Open original of ${item.filename}`}
          title="Open original"
          className="btn btn-icon hidden sm:inline-flex"
        >
          <ExternalLink aria-hidden className="size-4" />
        </a>
      </li>
    );
  }

  return (
    <li className="frame" data-rating={rating} style={{ '--ratio': frameRatio(item) } as React.CSSProperties}>
      <button type="button" onClick={onOpen} aria-label={`Open ${item.filename}`} className="frame-photo">
        {photo}
      </button>
      {viewMode === 'comfortable' && (
        <>
          <div className="frame-actions">{actions}</div>
          <p className="mt-1.5 flex gap-2 text-[13px] text-ink-soft">
            <span className="type-edge font-semibold text-ink">{rank}</span>
            <span className="truncate" title={item.filename}>
              {item.filename}
              {score}
            </span>
          </p>
        </>
      )}
    </li>
  );
};
