import React, { useState } from 'react';
import { ImagePlus, Terminal, Copy, Check } from 'lucide-react';

export const EmptyLibrary: React.FC = () => {
  const [copied, setCopied] = useState(false);
  const command = `.\\.venv\\Scripts\\python.exe -m app.ingest --path "C:\\path\\to\\your\\images"`;

  const handleCopy = () => {
    navigator.clipboard.writeText(command);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="flex flex-col items-center justify-center p-8 max-w-lg mx-auto text-center border border-dashed border-[var(--border)] rounded-2xl bg-[var(--surface)] mt-8 select-none shadow-xs">
      <div className="w-12 h-12 rounded-xl bg-[var(--surface-raised)] border border-[var(--border)] text-[var(--accent)] flex items-center justify-center mb-3.5">
        <ImagePlus className="w-6 h-6" />
      </div>

      <h3 className="text-base sm:text-lg font-semibold text-[var(--text)] mb-1.5">
        No Images in Library Yet
      </h3>

      <p className="text-xs sm:text-sm text-[var(--text-muted)] mb-5 max-w-sm leading-relaxed">
        Point the backend to your local folder of photos or screenshots to index them and start searching.
      </p>

      <div className="w-full bg-[var(--surface-raised)] rounded-xl p-3 text-left font-mono text-xs border border-[var(--border)] relative group">
        <div className="flex items-center justify-between text-[var(--text-dim)] mb-1.5 border-b border-[var(--border)] pb-1 text-[11px]">
          <div className="flex items-center gap-1.5">
            <Terminal className="w-3 h-3" />
            <span>Backend Terminal</span>
          </div>
          <button
            type="button"
            onClick={handleCopy}
            className="flex items-center gap-1 text-[10px] text-[var(--text-muted)] hover:text-[var(--text)] transition-colors cursor-pointer"
          >
            {copied ? <Check className="w-3 h-3 text-[var(--accent)]" /> : <Copy className="w-3 h-3" />}
            <span>{copied ? 'Copied' : 'Copy'}</span>
          </button>
        </div>
        <code className="text-[var(--text)] text-[11px] break-all block py-1">
          {command}
        </code>
      </div>
    </div>
  );
};
