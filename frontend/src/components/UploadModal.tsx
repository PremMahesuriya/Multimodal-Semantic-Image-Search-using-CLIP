import React, { useState, useRef } from 'react';
import { Upload, X, Folder, Image as ImageIcon, Check, AlertCircle, Loader2 } from 'lucide-react';
import { useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';

interface UploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess?: () => void;
}

export const UploadModal: React.FC<UploadModalProps> = ({ isOpen, onClose, onSuccess }) => {
  const queryClient = useQueryClient();
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<{ uploaded: number; skipped: number } | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const folderInputRef = useRef<HTMLInputElement>(null);

  if (!isOpen) return null;

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const filesArray = Array.from(e.target.files);
      setSelectedFiles((prev) => [...prev, ...filesArray]);
      setUploadResult(null);
      setErrorMessage(null);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files) {
      const filesArray = Array.from(e.dataTransfer.files);
      setSelectedFiles((prev) => [...prev, ...filesArray]);
      setUploadResult(null);
      setErrorMessage(null);
    }
  };

  const handleUpload = async () => {
    if (selectedFiles.length === 0 || isUploading) return;
    setIsUploading(true);
    setErrorMessage(null);

    try {
      const res = await api.uploadImages(selectedFiles);
      setUploadResult({ uploaded: res.uploaded, skipped: res.skipped });
      queryClient.invalidateQueries({ queryKey: ['health'] });
      setSelectedFiles([]);
      if (onSuccess) onSuccess();
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Upload failed';
      setErrorMessage(msg);
    } finally {
      setIsUploading(false);
    }
  };

  const handleClearSelected = () => {
    setSelectedFiles([]);
    setUploadResult(null);
    setErrorMessage(null);
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-gray-900/40 backdrop-blur-xs select-none animate-fade-in"
    >
      <div className="relative w-full max-w-lg bg-white rounded-2xl border border-gray-200 shadow-modal overflow-hidden text-gray-900 flex flex-col">
        {/* Modal Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-gray-200">
          <div>
            <h3 className="text-base font-semibold text-gray-900">Add Images to Library</h3>
            <p className="text-xs text-gray-500 mt-0.5">
              Select files or a folder to generate CLIP embeddings and add to search index.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100 transition-colors cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-5 space-y-4">
          {/* Drag & Drop Zone */}
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
            className={`border-2 border-dashed rounded-xl p-6 text-center transition-colors flex flex-col items-center justify-center cursor-pointer ${
              isDragging
                ? 'border-gray-900 bg-gray-50'
                : 'border-gray-300 hover:border-gray-400 bg-gray-50/50'
            }`}
            onClick={() => fileInputRef.current?.click()}
          >
            <div className="w-10 h-10 rounded-lg bg-white border border-gray-200 flex items-center justify-center text-gray-700 mb-2 shadow-xs">
              <Upload className="w-5 h-5" />
            </div>
            <p className="text-sm font-medium text-gray-900">
              Drag & drop images here, or browse
            </p>
            <p className="text-xs text-gray-500 mt-1">
              Supports JPEG, PNG, WebP, HEIC/HEIF
            </p>

            <div className="flex items-center gap-2 mt-4" onClick={(e) => e.stopPropagation()}>
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white border border-gray-300 text-xs font-medium text-gray-700 hover:bg-gray-50 transition-colors shadow-xs cursor-pointer"
              >
                <ImageIcon className="w-3.5 h-3.5 text-gray-500" />
                <span>Select Files</span>
              </button>

              <button
                type="button"
                onClick={() => folderInputRef.current?.click()}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white border border-gray-300 text-xs font-medium text-gray-700 hover:bg-gray-50 transition-colors shadow-xs cursor-pointer"
              >
                <Folder className="w-3.5 h-3.5 text-gray-500" />
                <span>Select Folder</span>
              </button>
            </div>

            {/* Hidden file & folder inputs */}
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

          {/* Selected Files List Preview */}
          {selectedFiles.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs text-gray-500">
                <span>{selectedFiles.length} file(s) selected</span>
                <button
                  type="button"
                  onClick={handleClearSelected}
                  className="text-gray-500 hover:text-red-700 transition-colors cursor-pointer"
                >
                  Clear list
                </button>
              </div>

              <div className="max-h-36 overflow-y-auto space-y-1 p-2 rounded-lg bg-gray-50 border border-gray-200 text-xs text-gray-700">
                {selectedFiles.slice(0, 10).map((file, i) => (
                  <div key={i} className="flex items-center justify-between truncate py-0.5">
                    <span className="truncate max-w-[80%]">{file.name}</span>
                    <span className="text-[11px] text-gray-400 font-mono">
                      {(file.size / 1024).toFixed(0)} KB
                    </span>
                  </div>
                ))}
                {selectedFiles.length > 10 && (
                  <p className="text-[11px] text-gray-500 text-center pt-1 border-t border-gray-200">
                    ...and {selectedFiles.length - 10} more files
                  </p>
                )}
              </div>
            </div>
          )}

          {/* Upload Success Banner */}
          {uploadResult && (
            <div className="p-3 rounded-lg bg-green-50 border border-green-200 text-xs text-green-800 flex items-start gap-2">
              <Check className="w-4 h-4 text-green-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold">Successfully Indexed!</p>
                <p className="mt-0.5">
                  Processed {uploadResult.uploaded} image(s) with CLIP ViT-B-16 and added to the search index.
                  {uploadResult.skipped > 0 && ` (${uploadResult.skipped} skipped)`}
                </p>
              </div>
            </div>
          )}

          {/* Error Banner */}
          {errorMessage && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-red-800 flex items-start gap-2">
              <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0 mt-0.5" />
              <span>{errorMessage}</span>
            </div>
          )}
        </div>

        {/* Modal Footer */}
        <div className="flex items-center justify-end gap-2 px-5 py-3 border-t border-gray-200 bg-gray-50">
          <button
            type="button"
            onClick={onClose}
            className="px-3.5 py-2 rounded-lg border border-gray-300 bg-white text-xs font-medium text-gray-700 hover:bg-gray-50 transition-colors cursor-pointer"
          >
            {uploadResult ? 'Done' : 'Cancel'}
          </button>

          {selectedFiles.length > 0 && (
            <button
              type="button"
              onClick={handleUpload}
              disabled={isUploading}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-gray-900 text-white text-xs font-medium hover:bg-gray-800 transition-colors disabled:opacity-50 shadow-xs cursor-pointer"
            >
              {isUploading ? (
                <>
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  <span>Encoding with CLIP...</span>
                </>
              ) : (
                <>
                  <Upload className="w-3.5 h-3.5" />
                  <span>Index {selectedFiles.length} Image(s)</span>
                </>
              )}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
