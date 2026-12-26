import React, { useState } from 'react';
import { Check, Copy, Plus } from 'lucide-react';

const COMMAND = String.raw`.\.venv\Scripts\python.exe -m app.ingest`;

interface EmptyLibraryProps {
  onAddPhotos: () => void;
}

export const EmptyLibrary: React.FC<EmptyLibraryProps> = ({ onAddPhotos }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    await navigator.clipboard?.writeText(COMMAND);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <section className="on-film max-w-3xl rounded-md bg-film p-6 text-film-text sm:p-8">
      <h2 className="type-wide text-2xl font-semibold">Your library is empty</h2>
      <p className="mt-2 text-film-faint">Add some photos and you can search them straight away.</p>
      <button type="button" onClick={onAddPhotos} className="btn btn-marker mt-5">
        <Plus aria-hidden className="size-4" />
        Add photos
      </button>
      <p className="mt-8 text-sm text-film-faint">
        For a large folder, set <code>LIBRARY_DIR</code> in <code>.env</code> to its path, then run this in the{' '}
        <code>backend</code> folder:
      </p>
      <div className="mt-2 flex items-center gap-3">
        <code className="min-w-0 flex-1 overflow-x-auto rounded border border-film-line px-3 py-2.5 text-sm whitespace-nowrap">
          {COMMAND}
        </code>
        <button type="button" onClick={handleCopy} className="btn btn-film">
          {copied ? <Check aria-hidden className="size-4" /> : <Copy aria-hidden className="size-4" />}
          {copied ? 'Copied' : 'Copy'}
        </button>
      </div>
    </section>
  );
};
