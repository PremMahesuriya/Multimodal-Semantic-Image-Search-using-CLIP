import React from 'react';

interface ErrorBannerProps {
  message: string;
  onRetry: () => void;
}

export const ErrorBanner: React.FC<ErrorBannerProps> = ({ message, onRetry }) => (
  <div role="alert" className="flex max-w-2xl flex-wrap items-center gap-4 rounded-md border border-danger bg-glass p-4">
    <p className="min-w-0 flex-1 basis-60">
      <strong className="font-semibold text-danger">Search did not finish.</strong> {message}
    </p>
    <button type="button" onClick={onRetry} className="btn">
      Try again
    </button>
  </div>
);
