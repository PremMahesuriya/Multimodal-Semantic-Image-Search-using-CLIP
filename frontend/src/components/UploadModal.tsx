import React, { useState, useRef } from 'react';
import { Check, Folder, Image as ImageIcon } from 'lucide-react';
import { useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';
import { Dialog } from './Dialog';

const IMAGE_NAME = /\.(jpe?g|png|webp|heic|heif)$/i;
// The server accepts at most 1000 files per request; small batches also allow progress
const UPLOAD_BATCH_SIZE = 16;

interface UploadModalProps {
  onClose: () => void;
}

export const UploadModal: React.FC<UploadModalProps> = ({ onClose }) => {
  const queryClient = useQueryClient();
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadedCount, setUploadedCount] = useState(0);
  const [uploadResult, setUploadResult] = useState<{ uploaded: number; skipped: number } | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const folderInputRef = useRef<HTMLInputElement>(null);

  const addFiles = (files: File[]) => {
    const images = files.filter((file) => IMAGE_NAME.test(file.name));
    setSelectedFiles((prev) => [...prev, ...images]);
    setUploadResult(null);
    setErrorMessage(
      files.length > 0 && images.length === 0 ? 'No supported images found in that selection.' : null
    );
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      addFiles(Array.from(e.target.files));
      // Reset so choosing the same file again still fires a change event
      e.target.value = '';
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && !isUploading) {
      addFiles(Array.from(e.dataTransfer.files));
    }
  };

  const handleUpload = async () => {
    if (selectedFiles.length === 0 || isUploading) return;
    setIsUploading(true);
    setErrorMessage(null);
    setUploadedCount(0);

    let done = 0;
    let uploaded = 0;
    let skipped = 0;
    try {
      while (done < selectedFiles.length) {
        const batch = selectedFiles.slice(done, done + UPLOAD_BATCH_SIZE);
        const res = await api.uploadImages(batch);
        done += batch.length;
        uploaded += res.uploaded;
        skipped += res.skipped;
        setUploadedCount(done);
      }
      setUploadResult({ uploaded, skipped });
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Upload failed';
      setErrorMessage(msg);
    } finally {
      // Keep only files not sent yet, so retrying after an error resumes where it stopped
      setSelectedFiles(selectedFiles.slice(done));
      queryClient.invalidateQueries({ queryKey: ['health'] });
      queryClient.invalidateQueries({ queryKey: ['search'] });
      queryClient.invalidateQueries({ queryKey: ['folders'] });
      setIsUploading(false);
    }
  };

  const handleClearSelected = () => {
    setSelectedFiles([]);
    setUploadResult(null);
    setErrorMessage(null);
  };

  const fileCount = `${selectedFiles.length} ${selectedFiles.length === 1 ? 'photo' : 'photos'}`;

  return (
    <Dialog
      label="Add photos"
      // Closing mid-upload would hide the progress and result
      onClose={() => !isUploading && onClose()}
      className="m-auto w-[min(34rem,calc(100vw-2rem))] rounded-lg bg-glass p-6 text-ink"
    >
      <h2 className="type-wide text-2xl font-semibold">Add photos</h2>
      <p className="mt-1 text-ink-soft">They are copied into your library and never leave this computer.</p>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        className={`mt-5 rounded-md border-2 border-dashed px-4 py-8 text-center transition-colors ${
          isDragging ? 'border-ink bg-marker/25' : 'border-line bg-white'
        }`}
      >
        <p className="font-semibold">Drop photos here</p>
        <p className="mt-1 text-sm text-ink-soft">JPEG, PNG, WebP or HEIC</p>
        <div className="mt-4 flex flex-wrap justify-center gap-2">
          <button type="button" disabled={isUploading} onClick={() => fileInputRef.current?.click()} className="btn">
            <ImageIcon aria-hidden className="size-4" />
            Choose photos
          </button>
          <button type="button" disabled={isUploading} onClick={() => folderInputRef.current?.click()} className="btn">
            <Folder aria-hidden className="size-4" />
            Choose a folder
          </button>
        </div>
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept="image/png,image/jpeg,image/webp,image/heic,image/heif,.png,.jpg,.jpeg,.webp,.heic,.heif"
          onChange={handleFileSelect}
          className="hidden"
        />
        <input
          ref={folderInputRef}
          type="file"
          multiple
          {...({ webkitdirectory: '', directory: '' } as React.InputHTMLAttributes<HTMLInputElement>)}
          onChange={handleFileSelect}
          className="hidden"
        />
      </div>

      {selectedFiles.length > 0 && !isUploading && (
        <div className="mt-4 text-sm">
          <div className="flex justify-between">
            <span className="font-semibold">{fileCount} ready to add</span>
            <button type="button" onClick={handleClearSelected} className="underline underline-offset-4">
              Remove all
            </button>
          </div>
          <ul className="mt-2 max-h-32 overflow-y-auto text-ink-soft">
            {selectedFiles.slice(0, 50).map((file, i) => (
              <li key={i} className="flex justify-between gap-4 py-0.5">
                <span className="truncate">{file.name}</span>
                <span className="shrink-0 tabular-nums">{Math.ceil(file.size / 1024).toLocaleString()} KB</span>
              </li>
            ))}
            {selectedFiles.length > 50 && <li className="py-0.5">and {selectedFiles.length - 50} more</li>}
          </ul>
        </div>
      )}

      <div aria-live="polite">
        {isUploading && (
          <div className="mt-4 text-sm">
            <p className="tabular-nums">
              Added {uploadedCount} of {selectedFiles.length}
            </p>
            <progress value={uploadedCount} max={selectedFiles.length} className="mt-2 h-2 w-full accent-ink" />
          </div>
        )}
        {uploadResult && (
          <p className="mt-4 flex items-start gap-2 text-sm">
            <Check aria-hidden className="mt-0.5 size-4 shrink-0 text-ok" />
            <span>
              {uploadResult.uploaded > 0
                ? `Added ${uploadResult.uploaded} ${uploadResult.uploaded === 1 ? 'photo' : 'photos'}. You can search for ${uploadResult.uploaded === 1 ? 'it' : 'them'} now.`
                : 'Nothing new to add.'}
              {uploadResult.skipped > 0 &&
                ` Skipped ${uploadResult.skipped} already in your library or not readable.`}
            </span>
          </p>
        )}
      </div>
      {errorMessage && (
        <p role="alert" className="mt-4 text-sm text-danger">
          {errorMessage}
        </p>
      )}

      <div className="mt-6 flex justify-end gap-2">
        <button type="button" onClick={onClose} disabled={isUploading} className="btn">
          {uploadResult ? 'Done' : 'Cancel'}
        </button>
        {selectedFiles.length > 0 && (
          <button type="button" onClick={handleUpload} disabled={isUploading} className="btn btn-ink">
            {isUploading ? 'Adding…' : `Add ${fileCount}`}
          </button>
        )}
      </div>
    </Dialog>
  );
};
