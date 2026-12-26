import React from 'react';

interface NoResultsProps {
  hasFilters: boolean;
  onClearFilters: () => void;
}

export const NoResults: React.FC<NoResultsProps> = ({ hasFilters, onClearFilters }) => (
  <div className="max-w-xl py-10">
    <h2 className="type-wide text-2xl font-semibold">No photos found</h2>
    <p className="mt-2 text-ink-soft">
      {hasFilters
        ? 'No photo passes all of your filters. Clear them to search the whole library.'
        : 'Describe what is visible in the photo, such as "a red car on a street", or type words that appear in it.'}
    </p>
    {hasFilters && (
      <button type="button" onClick={onClearFilters} className="btn btn-ink mt-5">
        Clear filters
      </button>
    )}
  </div>
);
