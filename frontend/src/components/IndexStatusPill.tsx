import React, { useState, useEffect } from 'react';
import { RefreshCw } from 'lucide-react';
import { useQueryClient } from '@tanstack/react-query';
import { useHealth, useIngestStatus } from '../hooks/useSearch';
import { api } from '../api/client';
import { photoCount } from '../lib/format';
import type { IngestStatusResponse } from '../api/types';

export const IndexStatusPill: React.FC = () => {
  const queryClient = useQueryClient();
  const { data: health, isLoading, isError } = useHealth();
  const [isPolling, setIsPolling] = useState(false);
  const [isTriggering, setIsTriggering] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successToast, setSuccessToast] = useState<string | null>(null);

  const { data: ingestStatus } = useIngestStatus(isPolling);

  useEffect(() => {
    if (ingestStatus?.state === 'completed') {
      setIsPolling(false);
      queryClient.invalidateQueries({ queryKey: ['health'] });
      queryClient.invalidateQueries({ queryKey: ['search'] });
      queryClient.invalidateQueries({ queryKey: ['folders'] });
      setSuccessToast(`Scan finished: ${ingestStatus.embedded} new`);
      setTimeout(() => setSuccessToast(null), 3000);
    } else if (ingestStatus?.state === 'failed') {
      setIsPolling(false);
      setErrorMessage('Scan failed');
      setTimeout(() => setErrorMessage(null), 4000);
    }
  }, [ingestStatus?.state, ingestStatus?.embedded, queryClient]);

  const handleReindex = async () => {
    if (isPolling || isTriggering) return;
    setIsTriggering(true);
    setErrorMessage(null);

    try {
      await api.triggerIngest();
      // Forget the previous run's "completed" state, or a fast rescan would never look finished
      queryClient.setQueryData<IngestStatusResponse>(['ingest-status'], {
        state: 'running', scanned: 0, embedded: 0, skipped: 0, failed: 0, total: 0,
      });
      setIsPolling(true);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Could not start the scan';
      setErrorMessage(msg);
      setTimeout(() => setErrorMessage(null), 4000);
    } finally {
      setIsTriggering(false);
    }
  };

  if (isLoading) return <p className="text-sm text-ink-soft">Connecting…</p>;

  if (isError) {
    return (
      <p role="status" className="text-sm font-semibold text-danger" title="Start the backend with run_backend.bat">
        Server not running
      </p>
    );
  }

  if (isPolling) {
    return (
      <p role="status" className="text-sm text-ink-soft tabular-nums">
        {ingestStatus?.total
          ? `Scanning ${ingestStatus.scanned.toLocaleString()} of ${ingestStatus.total.toLocaleString()}`
          : 'Scanning…'}
      </p>
    );
  }

  return (
    <div className="flex items-center gap-1">
      <p role="status" className={`text-sm tabular-nums ${errorMessage ? 'text-danger' : 'text-ink-soft'}`}>
        {errorMessage ?? successToast ?? photoCount(health?.indexed_images ?? 0)}
      </p>
      <button
        type="button"
        onClick={handleReindex}
        disabled={isTriggering}
        aria-label="Rescan library for new and deleted photos"
        title="Rescan library for new and deleted photos"
        className="hidden size-9 place-items-center rounded text-ink-soft sm:grid hover:text-ink"
      >
        <RefreshCw aria-hidden className="size-4" />
      </button>
    </div>
  );
};
