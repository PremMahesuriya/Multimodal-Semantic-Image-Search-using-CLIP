import React, { useEffect, useRef, useState } from 'react';
import { Search, X } from 'lucide-react';

const MAX_LENGTH = 300;

interface SearchBarProps {
  /** The query currently shown in the results; the field resets to it whenever it changes. */
  query: string;
  onSubmit: (value: string) => void;
  onClear: () => void;
  autoFocus?: boolean;
  large?: boolean;
}

export const SearchBar: React.FC<SearchBarProps> = ({ query, onSubmit, onClear, autoFocus, large }) => {
  const inputRef = useRef<HTMLInputElement>(null);
  const [value, setValue] = useState(query);
  const [syncedQuery, setSyncedQuery] = useState(query);
  if (query !== syncedQuery) {
    setSyncedQuery(query);
    setValue(query);
  }

  // '/' or Ctrl/Cmd+K focuses the field from anywhere, Esc leaves it
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (document.querySelector('dialog[open]')) return;
      const isTyping = ['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement?.tagName ?? '');
      const isShortcut = (e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k';
      if (isShortcut || (e.key === '/' && !isTyping)) {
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

  const isTooLong = value.length > MAX_LENGTH;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (value.trim() && !isTooLong) onSubmit(value.trim());
  };

  const handleClear = () => {
    setValue('');
    onClear();
    inputRef.current?.focus();
  };

  return (
    <form onSubmit={handleSubmit} role="search" className="w-full">
      <div
        className={`flex items-center rounded-md border bg-white focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-ink ${
          isTooLong ? 'border-danger' : 'border-ink'
        } ${large ? 'h-16 p-2 pl-4 sm:pl-5' : 'h-11 p-1 pl-3'}`}
      >
        <Search aria-hidden className={`shrink-0 text-ink-faint ${large ? 'size-5' : 'size-4'}`} />
        <input
          ref={inputRef}
          type="text"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          placeholder={large ? 'a zebra near some trees' : 'Describe a photo'}
          autoFocus={autoFocus}
          aria-label="Describe the photo you are looking for"
          aria-invalid={isTooLong}
          className={`h-full min-w-0 flex-1 bg-transparent px-3 outline-none placeholder:text-ink-faint ${
            large ? 'text-lg sm:text-xl' : 'text-base'
          }`}
        />
        {value.length > 0 && (
          <button
            type="button"
            onClick={handleClear}
            aria-label="Clear search"
            className="grid size-9 shrink-0 place-items-center rounded text-ink-faint hover:text-ink"
          >
            <X aria-hidden className="size-4" />
          </button>
        )}
        <button
          type="submit"
          aria-label="Search"
          className={`btn btn-ink h-full min-h-0 shrink-0 rounded ${large ? 'px-4 text-base sm:px-6' : ''}`}
        >
          {large ? 'Search' : <Search aria-hidden className="size-4" />}
        </button>
      </div>
      {isTooLong && (
        <p role="alert" className="mt-2 text-sm text-danger">
          That description is {value.length} characters long. Shorten it to {MAX_LENGTH} or fewer.
        </p>
      )}
    </form>
  );
};
