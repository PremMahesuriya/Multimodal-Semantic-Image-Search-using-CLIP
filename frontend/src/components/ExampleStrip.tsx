import React from 'react';
import { ArrowRight } from 'lucide-react';
import { useSearch } from '../hooks/useSearch';
import { frameRatio } from '../lib/format';

interface ExampleStripProps {
  query: string;
  href: string;
  onSelect: (query: string) => void;
}

/** One example sentence and the photos it finds in this library right now, shown as a strip of film. */
export const ExampleStrip: React.FC<ExampleStripProps> = ({ query, href, onSelect }) => {
  const { data, isError } = useSearch(query, 10);
  if (isError) return null;

  return (
    <a
      href={href}
      onClick={(e) => {
        // Let Ctrl/Cmd/Shift+click open a new tab as usual
        if (e.metaKey || e.ctrlKey || e.shiftKey) return;
        e.preventDefault();
        onSelect(query);
      }}
      className="group grid items-center gap-x-8 gap-y-3 md:grid-cols-[13rem_1fr]"
    >
      <span className="text-lg leading-snug font-semibold underline-offset-4 group-hover:underline md:text-xl">
        {query.slice(0, query.lastIndexOf(' ') + 1)}
        {/* Keeps the arrow on the same line as the last word */}
        <span className="whitespace-nowrap">
          {query.slice(query.lastIndexOf(' ') + 1)}
          <ArrowRight aria-hidden className="ml-2 inline size-4 transition-transform group-hover:translate-x-1" />
        </span>
      </span>
      <span className="strip" aria-hidden>
        {data
          ? data.results.map((item, i) => (
              <span key={item.id} style={{ '--ratio': frameRatio(item) } as React.CSSProperties}>
                <img src={item.thumb_url} alt="" decoding="async" className="develop" />
                {/* Result rank, printed on the film edge like a frame number */}
                <span className="type-edge text-[11px] text-edge">{i + 1}</span>
              </span>
            ))
          : Array.from({ length: 8 }, (_, i) => (
              <span key={i} style={{ '--ratio': 1.4 } as React.CSSProperties}>
                <span className="strip-blank" />
              </span>
            ))}
      </span>
    </a>
  );
};
