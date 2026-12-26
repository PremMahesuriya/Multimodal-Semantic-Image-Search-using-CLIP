import React, { useEffect, useRef, useState } from 'react';
import { Check, ChevronLeft, ChevronRight, Copy, ExternalLink, Images, ThumbsDown, ThumbsUp, X } from 'lucide-react';
import type { SearchResultItem } from '../api/types';
import { collectionName, foundBy } from '../lib/format';
import { Dialog } from './Dialog';

interface LightboxProps {
  items: SearchResultItem[];
  currentIndex: number;
  rating: number;
  devMode?: boolean;
  onClose: () => void;
  onNavigate: (newIndex: number) => void;
  onFindSimilar: (id: number) => void;
  onFeedback?: (id: number, rating: number) => void;
}

export const Lightbox: React.FC<LightboxProps> = ({
  items,
  currentIndex,
  rating,
  devMode,
  onClose,
  onNavigate,
  onFindSimilar,
  onFeedback,
}) => {
  const item = items[currentIndex];
  const currentThumbRef = useRef<HTMLButtonElement>(null);
  const [copiedId, setCopiedId] = useState<number | null>(null);
  const hasPrevious = currentIndex > 0;
  const hasNext = currentIndex < items.length - 1;

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      // Leave browser shortcuts such as Ctrl+S alone
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === 'ArrowLeft' && hasPrevious) onNavigate(currentIndex - 1);
      else if (e.key === 'ArrowRight' && hasNext) onNavigate(currentIndex + 1);
      else if (e.key.toLowerCase() === 's') onFindSimilar(item.id);
      else return;
      e.preventDefault();
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [currentIndex, hasPrevious, hasNext, item, onNavigate, onFindSimilar]);

  useEffect(() => {
    currentThumbRef.current?.scrollIntoView({ inline: 'center', block: 'nearest' });
  }, [currentIndex]);

  const handleCopyName = async () => {
    await navigator.clipboard?.writeText(item.filename);
    setCopiedId(item.id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const facts = [
    ['Found by', foundBy(item)],
    ['Collection', item.folder ? collectionName(item.folder) : 'Library'],
    ['Size', `${item.width} × ${item.height} pixels`],
    ...(devMode ? [['Score', item.score.toFixed(4)]] : []),
  ];

  return (
    <Dialog
      label={`Photo ${currentIndex + 1} of ${items.length}: ${item.filename}`}
      onClose={onClose}
      className="on-film m-0 h-dvh max-h-none w-screen max-w-none bg-film text-film-text"
    >
      <div className="flex h-full flex-col lg:grid lg:grid-cols-[1fr_20rem] lg:grid-rows-[1fr_auto]">
        <div className="relative min-h-0 flex-1 p-3 sm:p-6">
          <img
            key={item.id}
            src={item.file_url}
            alt={item.filename}
            onError={(e) => {
              // Most browsers cannot display HEIC originals: fall back to the JPEG thumbnail
              if (!e.currentTarget.src.endsWith(item.thumb_url)) e.currentTarget.src = item.thumb_url;
            }}
            className="h-full w-full object-contain"
          />
          <button
            type="button"
            onClick={() => onNavigate(currentIndex - 1)}
            disabled={!hasPrevious}
            aria-label="Previous photo"
            className="btn btn-film btn-icon absolute top-1/2 left-3 -translate-y-1/2 disabled:invisible sm:left-6"
          >
            <ChevronLeft aria-hidden className="size-5" />
          </button>
          <button
            type="button"
            onClick={() => onNavigate(currentIndex + 1)}
            disabled={!hasNext}
            aria-label="Next photo"
            className="btn btn-film btn-icon absolute top-1/2 right-3 -translate-y-1/2 disabled:invisible sm:right-6"
          >
            <ChevronRight aria-hidden className="size-5" />
          </button>
        </div>

        <aside className="flex max-h-[42dvh] flex-col gap-5 overflow-y-auto border-film-line p-4 max-lg:border-t lg:row-span-2 lg:max-h-none lg:border-l lg:p-6">
          <div className="flex items-start gap-2 pr-12">
            <h2 className="min-w-0 text-lg leading-snug font-semibold break-words">{item.filename}</h2>
            <button
              type="button"
              onClick={handleCopyName}
              aria-label={copiedId === item.id ? 'File name copied' : 'Copy file name'}
              title="Copy file name"
              className="grid size-7 shrink-0 place-items-center rounded text-film-faint hover:text-film-text"
            >
              {copiedId === item.id ? <Check aria-hidden className="size-4" /> : <Copy aria-hidden className="size-4" />}
            </button>
          </div>

          <div className="flex flex-wrap gap-2 lg:flex-col">
            <button type="button" onClick={() => onFindSimilar(item.id)} className="btn btn-marker">
              <Images aria-hidden className="size-4" />
              Find similar photos
            </button>
            <a href={item.file_url} target="_blank" rel="noopener noreferrer" className="btn btn-film">
              <ExternalLink aria-hidden className="size-4" />
              Open original
            </a>
          </div>

          {onFeedback && (
            <div role="group" aria-label="Is this a good match?">
              <p className="mb-2 text-sm text-film-faint">Is this a good match?</p>
              <div className="flex gap-2">
                <button
                  type="button"
                  aria-pressed={rating === 1}
                  onClick={() => onFeedback(item.id, rating === 1 ? 0 : 1)}
                  className="btn btn-film flex-1"
                >
                  <ThumbsUp aria-hidden className="size-4" />
                  Yes
                </button>
                <button
                  type="button"
                  aria-pressed={rating === -1}
                  onClick={() => onFeedback(item.id, rating === -1 ? 0 : -1)}
                  className="btn btn-film flex-1"
                >
                  <ThumbsDown aria-hidden className="size-4" />
                  No
                </button>
              </div>
            </div>
          )}

          <dl className="grid grid-cols-[auto_1fr] gap-x-5 gap-y-1.5 text-sm">
            {facts.map(([name, value]) => (
              <React.Fragment key={name}>
                <dt className="text-film-faint">{name}</dt>
                <dd>{value}</dd>
              </React.Fragment>
            ))}
          </dl>

          <p className="mt-auto hidden text-sm leading-relaxed text-film-faint lg:block">
            <kbd>←</kbd> <kbd>→</kbd> to move, <kbd>S</kbd> for similar photos, <kbd>Esc</kbd> to close
          </p>
        </aside>

        {/* The other results, as the strip of film this frame belongs to */}
        <div className="hidden gap-1.5 overflow-x-auto border-t border-film-line px-6 pt-3 pb-2 sm:flex">
          {items.map((other, index) => (
            <button
              key={other.id}
              ref={index === currentIndex ? currentThumbRef : undefined}
              type="button"
              onClick={() => onNavigate(index)}
              aria-label={`Show photo ${index + 1}, ${other.filename}`}
              aria-current={index === currentIndex}
              className="group shrink-0 text-left outline-offset-0"
            >
              <img
                src={other.thumb_url}
                alt=""
                loading="lazy"
                className="h-14 w-20 object-cover opacity-60 group-hover:opacity-100 group-aria-[current=true]:opacity-100 group-aria-[current=true]:ring-2 group-aria-[current=true]:ring-marker"
              />
              <span className="type-edge text-[11px] text-edge">{index + 1}</span>
            </button>
          ))}
        </div>
      </div>

      <button
        type="button"
        onClick={onClose}
        aria-label="Close"
        className="btn btn-film btn-icon absolute top-3 right-3 lg:top-5 lg:right-5"
      >
        <X aria-hidden className="size-5" />
      </button>
    </Dialog>
  );
};
