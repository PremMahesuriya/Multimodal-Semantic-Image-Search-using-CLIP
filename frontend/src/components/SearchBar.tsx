import React, { useEffect, useRef } from 'react';
import { Search, X, ArrowRight } from 'lucide-react';

interface SearchBarProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: (value: string) => void;
  onClear: () => void;
  placeholder?: string;
  autoFocus?: boolean;
  size?: 'md' | 'lg';
}

export const SearchBar: React.FC<SearchBarProps> = ({
  value,
  onChange,
  onSubmit,
  onClear,
  placeholder = "Search images or text on screen...",
  autoFocus = false,
  size = 'md',
}) => {
  const inputRef = useRef<HTMLInputElement>(null);

  // Keyboard shortcut: '/' or 'Cmd+K' / 'Ctrl+K' focuses search input
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      const isCmdK = (e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k';
      const isSlash =
        e.key === '/' &&
        document.activeElement !== inputRef.current &&
        !['INPUT', 'TEXTAREA'].includes(document.activeElement?.tagName || '');

      if (isCmdK || isSlash) {
        e.preventDefault();
        inputRef.current?.focus();
        inputRef.current?.select();
      } else if (e.key === 'Escape' && document.activeElement === inputRef.current) {
        inputRef.current?.blur();
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (value.trim().length > 0 && value.length <= 300) {
      onSubmit(value.trim());
    }
  };

  const isTooLong = value.length > 300;
  const isLarge = size === 'lg';

  return (
    <form onSubmit={handleSubmit} role="search" className="w-full relative">
      <div
        className={`search-bar-container flex items-center w-full transition-all ${
          isLarge ? 'px-4 py-3.5 text-base rounded-2xl' : 'px-3.5 py-2 text-sm rounded-xl'
        } ${
          isTooLong
            ? '!border-red-400 bg-red-50/50'
            : ''
        }`}
      >
        <Search
          className={`text-[var(--text-secondary)] flex-shrink-0 ${
            isLarge ? 'w-5 h-5 mr-3' : 'w-4 h-4 mr-2.5'
          }`}
        />
        <input
          ref={inputRef}
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          autoFocus={autoFocus}
          maxLength={350}
          aria-label="Search images"
          className="search-input w-full bg-transparent text-[var(--text-primary)] focus:outline-none"
        />

        <div className="flex items-center gap-1.5 ml-2 flex-shrink-0">
          {value.length > 0 ? (
            <>
              <button
                type="button"
                onClick={onClear}
                aria-label="Clear search"
                className="p-1 rounded-md text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-raised)] transition-colors cursor-pointer"
                title="Clear input (Esc)"
              >
                <X className="w-4 h-4" />
              </button>
              <button
                type="submit"
                aria-label="Submit search"
                className="inline-flex items-center justify-center p-1.5 rounded-lg bg-[var(--accent-blue)] text-white hover:bg-[var(--accent-blue-hover)] transition-colors shadow-xs cursor-pointer"
                title="Search (Enter)"
              >
                <ArrowRight className="w-4 h-4" />
              </button>
            </>
          ) : (
            <div className="hidden sm:flex items-center gap-1 select-none pointer-events-none">
              <kbd title="Press / to focus">/</kbd>
            </div>
          )}
        </div>
      </div>
      {isTooLong && (
        <p className="text-xs text-red-600 mt-1 pl-2">
          Query is {value.length} characters (maximum is 300).
        </p>
      )}
    </form>
  );
};
