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
  const [isScanShown, setIsScanShown] = useState(false);
  const [isTriggering, setIsTriggering] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const { data: ingestStatus } = useIngestStatus(isScanShown);
  const scanState = isScanShown ? ingestStatus?.state : undefined;
  const isScanDone = scanState === 'completed' || scanState === 'failed';
  const isPolling = isScanShown && !isScanDone;

  // Refresh everything a scan can change, then show its outcome for a few seconds
  useEffect(() => {
    if (!isScanDone) return;
    for (const key of ['health', 'search', 'folders']) queryClient.invalidateQueries({ queryKey: [key] });
    const timer = setTimeout(() => setIsScanShown(false), 4000);
    return () => clearTimeout(timer);
  }, [isScanDone, queryClient]);

  const failure = errorMessage ?? (scanState === 'failed' ? 'Scan failed' : null);
  const success = scanState === 'completed' ? `Scan finished: ${ingestStatus?.embedded ?? 0} new` : null;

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
      setIsScanShown(true);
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
      <p role="status" className={`text-sm tabular-nums ${failure ? 'text-danger' : 'text-ink-soft'}`}>
        {failure ?? success ?? photoCount(health?.indexed_images ?? 0)}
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
