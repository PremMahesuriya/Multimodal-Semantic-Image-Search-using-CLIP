import React from 'react';
import { SearchX, RotateCcw } from 'lucide-react';

interface NoResultsProps {
  query: string;
  onClearFilters?: () => void;
  hasFilters?: boolean;
}

export const NoResults: React.FC<NoResultsProps> = ({ query, onClearFilters, hasFilters }) => {
  return (
    <div className="flex flex-col items-center justify-center p-12 text-center max-w-lg mx-auto my-6 animate-fade-in select-none">
      <div className="w-12 h-12 rounded-xl bg-[var(--surface)] border border-[var(--border)] text-[var(--text-muted)] flex items-center justify-center mb-4 shadow-xs">
        <SearchX className="w-5 h-5 text-[var(--text-dim)]" />
      </div>

      <h3 className="text-base sm:text-lg font-semibold text-[var(--text)] mb-1.5">
        No matching images found
      </h3>

      <p className="text-xs sm:text-sm text-[var(--text-muted)] leading-relaxed mb-5">
        No results in your library matched <span className="font-semibold text-[var(--text)]">"{query}"</span>.
      </p>

      {hasFilters && onClearFilters && (
        <button
          type="button"
          onClick={onClearFilters}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[var(--surface-raised)] border border-[var(--border)] text-xs font-medium text-[var(--text)] hover:bg-[var(--surface)] transition-colors mb-5 shadow-xs"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          <span>Reset active filters</span>
        </button>
      )}

      <div className="text-xs text-[var(--text-muted)] bg-[var(--surface)] border border-[var(--border)] rounded-xl p-4 text-left w-full space-y-2 shadow-xs">
        <p className="font-medium text-[var(--text)]">Search tips:</p>
        <ul className="space-y-1 text-[var(--text-muted)] list-disc list-inside">
          <li>Describe visual contents or objects (e.g. <span className="text-[var(--text)] font-mono">"mountain sunset"</span>, <span className="text-[var(--text)] font-mono">"laptop on desk"</span>)</li>
          <li>For screenshots, type words or error codes visible on screen (e.g. <span className="text-[var(--text)] font-mono">"swi prolog"</span>, <span className="text-[var(--text)] font-mono">"404 error"</span>)</li>
          <li>Keep queries concise — simple phrases usually yield the best CLIP matches</li>
        </ul>
      </div>
    </div>
  );
};
