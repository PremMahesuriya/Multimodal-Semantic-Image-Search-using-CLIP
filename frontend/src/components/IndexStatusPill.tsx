import React, { useState, useEffect } from 'react';
import { Database, Cpu, RefreshCw, Check } from 'lucide-react';
import { useQueryClient } from '@tanstack/react-query';
import { useHealth, useIngestStatus } from '../hooks/useSearch';
import { api } from '../api/client';

interface IndexStatusPillProps {
  devMode?: boolean;
}

export const IndexStatusPill: React.FC<IndexStatusPillProps> = ({ devMode }) => {
  const queryClient = useQueryClient();
  const { data: health, isLoading } = useHealth();
  const [isPolling, setIsPolling] = useState(false);
  const [isTriggering, setIsTriggering] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successToast, setSuccessToast] = useState<string | null>(null);

  const { data: ingestStatus } = useIngestStatus(isPolling);

  useEffect(() => {
    if (ingestStatus?.state === 'running') {
      setIsPolling(true);
    } else if (ingestStatus?.state === 'completed') {
      setIsPolling(false);
      queryClient.invalidateQueries({ queryKey: ['health'] });
      setSuccessToast(`Scanned ${ingestStatus.scanned || 0} files`);
      setTimeout(() => setSuccessToast(null), 3000);
    } else if (ingestStatus?.state === 'failed') {
      setIsPolling(false);
      setErrorMessage('Indexing failed');
      setTimeout(() => setErrorMessage(null), 4000);
    }
  }, [ingestStatus?.state, ingestStatus?.scanned, queryClient]);

  const handleReindex = async () => {
    if (isPolling || isTriggering) return;
    setIsTriggering(true);
    setErrorMessage(null);

    try {
      await api.triggerIngest();
      setIsPolling(true);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Could not start indexing';
      setErrorMessage(msg);
      setTimeout(() => setErrorMessage(null), 4000);
    } finally {
      setIsTriggering(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center gap-2 px-2.5 py-1 rounded-lg text-xs bg-white border border-gray-200 text-gray-500 animate-pulse">
        <span className="w-1.5 h-1.5 rounded-full bg-gray-400"></span>
        <span>Connecting...</span>
      </div>
    );
  }

  const count = health?.indexed_images ?? 0;
  const modelId = health?.model_id ?? 'CLIP';
  const isRunning = isPolling || ingestStatus?.state === 'running';

  return (
    <div className="flex items-center gap-2">
      {errorMessage && (
        <span className="text-xs text-red-700 font-medium px-2 py-0.5 rounded bg-red-50 border border-red-200">
          {errorMessage}
        </span>
      )}

      {successToast && (
        <span className="text-xs text-green-700 font-medium px-2 py-0.5 rounded bg-green-50 border border-green-200 flex items-center gap-1">
          <Check className="w-3 h-3" />
          {successToast}
        </span>
      )}

      <div className="flex items-center gap-2 px-2.5 py-1 rounded-lg text-xs bg-[var(--bg-card)] border border-[var(--border-color)] text-[var(--text-secondary)] shadow-xs select-none">
        {isRunning ? (
          <>
            <RefreshCw className="w-3 h-3 text-[var(--accent-blue)] animate-spin" />
            <span className="font-medium text-[var(--text-primary)]">
              {ingestStatus?.total && ingestStatus.total > 0
                ? `Indexing ${ingestStatus.scanned}/${ingestStatus.total}`
                : 'Indexing...'}
            </span>
          </>
        ) : (
          <>
            <span className="w-2 h-2 rounded-full bg-[var(--success-green)] shadow-xs"></span>
            <Database className="w-3 h-3 text-[var(--text-secondary)]" />
            <span className="font-semibold text-[var(--text-primary)]">{count.toLocaleString()}</span>
            <span className="hidden sm:inline text-[var(--text-secondary)]">images</span>

            <button
              type="button"
              onClick={handleReindex}
              disabled={isTriggering || isRunning}
              className="ml-0.5 p-1 rounded hover:text-[var(--text-primary)] hover:bg-[var(--surface-raised)] transition-colors text-[var(--text-secondary)] cursor-pointer"
              title="Rescan library for changes"
            >
              <RefreshCw className={`w-3 h-3 ${isTriggering ? 'animate-spin' : ''}`} />
            </button>
          </>
        )}

        {devMode && (
          <span className="hidden md:flex items-center gap-1 border-l border-[var(--border-color)] pl-2 text-[var(--text-dim)] font-mono text-[11px]">
            <Cpu className="w-3 h-3" />
            {modelId}
          </span>
        )}
      </div>
    </div>
  );
};
