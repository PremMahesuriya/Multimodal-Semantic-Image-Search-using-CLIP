import React from 'react';
import { AlertCircle, RotateCcw } from 'lucide-react';

interface ErrorBannerProps {
  message: string;
  onRetry: () => void;
}

export const ErrorBanner: React.FC<ErrorBannerProps> = ({ message, onRetry }) => {
  return (
    <div className="flex items-center justify-between p-4 my-4 rounded-xl border border-red-500/30 bg-red-500/10 text-red-500 max-w-xl mx-auto text-sm">
      <div className="flex items-center gap-3">
        <AlertCircle className="w-5 h-5 flex-shrink-0" />
        <span>{message}</span>
      </div>
      <button
        type="button"
        onClick={onRetry}
        className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-red-500 text-white font-medium hover:bg-red-600 transition-colors ml-4 flex-shrink-0 text-xs"
      >
        <RotateCcw className="w-3.5 h-3.5" />
        Retry
      </button>
    </div>
  );
};
