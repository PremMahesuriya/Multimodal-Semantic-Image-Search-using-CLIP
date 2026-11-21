import React, { useEffect, useState, useRef } from 'react';
import {
  X,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  Layers,
  ThumbsUp,
  ThumbsDown,
  Copy,
  Check,
  Info,
  FileText,
} from 'lucide-react';
import type { SearchResultItem } from '../api/types';

interface LightboxProps {
  items: SearchResultItem[];
  currentIndex: number;
  onClose: () => void;
  onNavigate: (newIndex: number) => void;
  onFindSimilar?: (id: number) => void;
  onFeedback?: (id: number, rating: number) => void;
  rating?: number;
  devMode?: boolean;
}

export const Lightbox: React.FC<LightboxProps> = ({
  items,
  currentIndex,
  onClose,
  onNavigate,
  onFindSimilar,
  onFeedback,
  rating = 0,
  devMode,
}) => {
  const currentItem = items[currentIndex];
  const dialogRef = useRef<HTMLDivElement>(null);
  const [showInspector, setShowInspector] = useState(true);
  const [copiedFilename, setCopiedFilename] = useState(false);

  // Keyboard navigation
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        onClose();
      } else if (e.key === 'ArrowLeft' && currentIndex > 0) {
        e.preventDefault();
        onNavigate(currentIndex - 1);
      } else if (e.key === 'ArrowRight' && currentIndex < items.length - 1) {
        e.preventDefault();
        onNavigate(currentIndex + 1);
      } else if (e.key.toLowerCase() === 's' && onFindSimilar && currentItem) {
        e.preventDefault();
        onFindSimilar(currentItem.id);
        onClose();
      } else if (e.key.toLowerCase() === 'i') {
        e.preventDefault();
        setShowInspector((prev) => !prev);
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [currentIndex, items.length, onClose, onNavigate, onFindSimilar, currentItem]);

  // Lock background scroll
  useEffect(() => {
    const originalOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = originalOverflow;
    };
  }, []);

  const handleCopyFilename = () => {
    if (!currentItem) return;
    navigator.clipboard.writeText(currentItem.filename);
    setCopiedFilename(true);
    setTimeout(() => setCopiedFilename(false), 2000);
  };

  if (!currentItem) return null;

  const matchPercent = Math.min(99, Math.max(1, Math.round(currentItem.score * 100)));

  return (
    <div
      ref={dialogRef}
      role="dialog"
      aria-modal="true"
      aria-label={`Image viewer for ${currentItem.filename}`}
      className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6 bg-gray-900/40 backdrop-blur-xs select-none animate-fade-in"
    >
      {/* Light Clean Desktop Window Container */}
      <div className="relative w-full max-w-6xl h-[92vh] flex flex-col bg-white rounded-2xl border border-gray-200 shadow-modal overflow-hidden text-gray-900">
        {/* Top Header Bar */}
        <div className="flex items-center justify-between px-5 py-3 border-b border-gray-200 bg-white flex-shrink-0">
          <div className="flex items-center gap-3 min-w-0">
            <span className="text-xs font-mono text-gray-500 px-2 py-0.5 rounded bg-gray-100 border border-gray-200">
              {currentIndex + 1} / {items.length}
            </span>
            <span className="text-sm font-semibold text-gray-900 truncate max-w-xs sm:max-w-md">
              {currentItem.filename}
            </span>
            <span className="text-xs text-gray-500 hidden sm:inline">
              {currentItem.width} × {currentItem.height} px
            </span>
          </div>

          <div className="flex items-center gap-1.5">
            {/* Toggle Details Button */}
            <button
              type="button"
              onClick={() => setShowInspector(!showInspector)}
              aria-label="Toggle details sidebar"
              className={`p-1.5 rounded-lg border transition-colors ${
                showInspector ? 'bg-gray-100 border-gray-300 text-gray-900' : 'border-transparent text-gray-500 hover:text-gray-900 hover:bg-gray-100'
              }`}
              title="Toggle Details (I)"
            >
              <Info className="w-4 h-4" />
            </button>

            <a
              href={currentItem.file_url}
              target="_blank"
              rel="noopener noreferrer"
              aria-label="Open full image in new tab"
              className="p-1.5 rounded-lg text-gray-500 hover:text-gray-900 hover:bg-gray-100 transition-colors"
              title="Open original file"
            >
              <ExternalLink className="w-4 h-4" />
            </a>

            <button
              type="button"
              onClick={onClose}
              aria-label="Close image viewer"
              className="p-1.5 rounded-lg text-gray-500 hover:text-gray-900 hover:bg-gray-100 transition-colors ml-1 cursor-pointer"
              title="Close viewer (Esc)"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Main Content Area */}
        <div className="relative flex-1 flex min-h-0 overflow-hidden">
          {/* Main Photo Canvas */}
          <div className="relative flex-1 flex items-center justify-center p-6 bg-gray-50 overflow-hidden">
            {/* Previous Button */}
            {currentIndex > 0 && (
              <button
                type="button"
                onClick={() => onNavigate(currentIndex - 1)}
                aria-label="Previous image"
                className="absolute left-4 z-10 p-2 rounded-full bg-white text-gray-700 hover:text-gray-900 border border-gray-200 transition-all shadow-sm hover:scale-105 cursor-pointer"
                title="Previous (←)"
              >
                <ChevronLeft className="w-5 h-5" />
              </button>
            )}

            {/* Photo */}
            <img
              src={currentItem.file_url}
              alt={currentItem.filename}
              className="max-w-full max-h-full object-contain rounded-lg shadow-sm"
            />

            {/* Next Button */}
            {currentIndex < items.length - 1 && (
              <button
                type="button"
                onClick={() => onNavigate(currentIndex + 1)}
                aria-label="Next image"
                className="absolute right-4 z-10 p-2 rounded-full bg-white text-gray-700 hover:text-gray-900 border border-gray-200 transition-all shadow-sm hover:scale-105 cursor-pointer"
                title="Next (→)"
              >
                <ChevronRight className="w-5 h-5" />
              </button>
            )}
          </div>

          {/* Clean White Side Inspector */}
          {showInspector && (
            <aside className="w-72 sm:w-80 border-l border-gray-200 bg-white p-5 flex flex-col justify-between overflow-y-auto flex-shrink-0 animate-fade-in">
              <div className="space-y-5">
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-gray-500 mb-1.5">
                    File Details
                  </p>
                  <div className="p-3 rounded-lg bg-gray-50 border border-gray-200 space-y-2">
                    <div className="flex items-start justify-between gap-2">
                      <p className="text-xs text-gray-900 font-medium break-all">{currentItem.filename}</p>
                      <button
                        type="button"
                        onClick={handleCopyFilename}
                        className="p-1 rounded text-gray-500 hover:text-gray-900 hover:bg-gray-200 transition-colors flex-shrink-0 cursor-pointer"
                        title="Copy filename"
                      >
                        {copiedFilename ? <Check className="w-3.5 h-3.5 text-green-600" /> : <Copy className="w-3.5 h-3.5" />}
                      </button>
                    </div>
                    <div className="grid grid-cols-2 gap-2 text-[11px] text-gray-600 pt-1 border-t border-gray-200">
                      <div>
                        <span className="text-gray-400 block">Dimensions</span>
                        <span className="font-mono text-gray-800">{currentItem.width} × {currentItem.height}</span>
                      </div>
                      <div>
                        <span className="text-gray-400 block">Folder</span>
                        <span className="capitalize text-gray-800">{currentItem.folder || 'Default'}</span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Match Information */}
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-gray-500 mb-1.5">
                    Search Retrieval
                  </p>
                  <div className="p-3 rounded-lg bg-gray-50 border border-gray-200 space-y-2.5">
                    <div className="flex items-center justify-between text-xs">
                      <span className="text-gray-600">Match Type</span>
                      {currentItem.match_type === 'exact_text' ? (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-medium bg-gray-100 text-gray-800 border border-gray-200">
                          <FileText className="w-2.5 h-2.5 text-gray-600" /> Text Match
                        </span>
                      ) : currentItem.match_type === 'hybrid' ? (
                        <span className="px-2 py-0.5 rounded text-[10px] font-medium bg-gray-100 text-gray-800 border border-gray-200">
                          Hybrid RRF
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded text-[10px] font-medium bg-gray-100 text-gray-800 border border-gray-200">
                          CLIP Visual
                        </span>
                      )}
                    </div>

                    <div className="flex items-center justify-between text-xs">
                      <span className="text-gray-600">Score</span>
                      <span className="font-mono text-gray-900 font-semibold">
                        {matchPercent}% {devMode && `(${currentItem.score.toFixed(4)})`}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Actions */}
                <div className="space-y-2">
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-gray-500 mb-1.5">
                    Actions
                  </p>
                  {onFindSimilar && (
                    <button
                      type="button"
                      onClick={() => {
                        onFindSimilar(currentItem.id);
                        onClose();
                      }}
                      className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-gray-900 hover:bg-gray-800 text-white text-xs font-medium transition-colors shadow-xs cursor-pointer"
                      title="Find visually similar images (S)"
                    >
                      <Layers className="w-3.5 h-3.5" />
                      <span>Find Similar Images</span>
                    </button>
                  )}

                  <a
                    href={currentItem.file_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-gray-100 hover:bg-gray-200 text-gray-800 text-xs font-medium transition-colors border border-gray-200"
                  >
                    <ExternalLink className="w-3.5 h-3.5 text-gray-500" />
                    <span>Open Full Resolution</span>
                  </a>
                </div>

                {/* Feedback section */}
                {onFeedback && (
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-gray-500 mb-1.5">
                      Feedback
                    </p>
                    <div className="grid grid-cols-2 gap-2">
                      <button
                        type="button"
                        onClick={() => onFeedback(currentItem.id, rating === 1 ? 0 : 1)}
                        className={`flex items-center justify-center gap-1.5 py-1.5 rounded-lg text-xs font-medium border transition-colors cursor-pointer ${
                          rating === 1
                            ? 'bg-green-50 border-green-300 text-green-800 font-semibold'
                            : 'bg-white border-gray-200 text-gray-600 hover:bg-gray-50'
                        }`}
                      >
                        <ThumbsUp className="w-3 h-3" />
                        <span>Relevant</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => onFeedback(currentItem.id, rating === -1 ? 0 : -1)}
                        className={`flex items-center justify-center gap-1.5 py-1.5 rounded-lg text-xs font-medium border transition-colors cursor-pointer ${
                          rating === -1
                            ? 'bg-red-50 border-red-300 text-red-800 font-semibold'
                            : 'bg-white border-gray-200 text-gray-600 hover:bg-gray-50'
                        }`}
                      >
                        <ThumbsDown className="w-3 h-3" />
                        <span>Not Relevant</span>
                      </button>
                    </div>
                  </div>
                )}
              </div>

              {/* Keyboard Shortcuts Hint */}
              <div className="pt-4 border-t border-gray-200 text-[10px] text-gray-400 space-y-1">
                <div className="flex items-center justify-between">
                  <span>Navigate</span>
                  <span className="font-mono">← / →</span>
                </div>
                <div className="flex items-center justify-between">
                  <span>Find Similar</span>
                  <span className="font-mono">S</span>
                </div>
                <div className="flex items-center justify-between">
                  <span>Toggle Details</span>
                  <span className="font-mono">I</span>
                </div>
                <div className="flex items-center justify-between">
                  <span>Close</span>
                  <span className="font-mono">Esc</span>
                </div>
              </div>
            </aside>
          )}
        </div>
      </div>
    </div>
  );
};
