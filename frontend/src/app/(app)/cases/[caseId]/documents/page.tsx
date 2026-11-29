"use client";

import { use, useRef, useState, useCallback } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { documents as docsApi, ApiClientError, USE_MOCKS } from "@/lib/api";
import { MOCK_DOCUMENTS } from "@/lib/mocks";
import {
  Upload,
  FileText,
  File,
  CheckCircle2,
  Clock,
  AlertCircle,
  Trash2,
  RefreshCw,
} from "@/components/icons";
import { Badge } from "@/components/ui/badge";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { Alert } from "@/components/ui/alert";
import { useToast } from "@/components/ui/toast";
import { formatBytes, formatDateShort, cn } from "@/lib/utils";
import type { Document, DocumentStatus } from "@/types";

const ACCEPTED_TYPES = [
  "application/pdf",
  "image/jpeg",
  "image/png",
  "text/plain",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "message/rfc822",
];
const MAX_SIZE_BYTES = 25 * 1024 * 1024; // 25MB

function resolveFileMediaType(file: File): string {
  if (file.type === "image/jpg") return "image/jpeg";
  if (file.type) return file.type;
  const lower = file.name.toLowerCase();
  if (lower.endsWith(".pdf")) return "application/pdf";
  if (lower.endsWith(".jpg") || lower.endsWith(".jpeg")) return "image/jpeg";
  if (lower.endsWith(".png")) return "image/png";
  if (lower.endsWith(".txt")) return "text/plain";
  if (lower.endsWith(".docx")) {
    return "application/vnd.openxmlformats-officedocument.wordprocessingml.document";
  }
  if (lower.endsWith(".eml")) return "message/rfc822";
  return "";
}

function docStatusBadge(status: DocumentStatus) {
  const map: Record<DocumentStatus, { label: string; variant: "blue" | "green" | "amber" | "slate" | "red" | "purple"; icon: React.ReactNode }> = {
    quarantined: { label: "Scanning", variant: "amber", icon: <Clock size={11} /> },
    accepted: { label: "Accepted", variant: "blue", icon: <Clock size={11} /> },
    processing: { label: "Extracting", variant: "blue", icon: <Clock size={11} /> },
    ready: { label: "Ready", variant: "green", icon: <CheckCircle2 size={11} /> },
    failed: { label: "Failed", variant: "red", icon: <AlertCircle size={11} /> },
    deletion_pending: { label: "Deleting…", variant: "slate", icon: <Clock size={11} /> },
    deleted: { label: "Deleted", variant: "slate", icon: null },
  };
  const { label, variant, icon } = map[status] ?? { label: status, variant: "slate", icon: null };
  return <Badge variant={variant} className="gap-1">{icon}{label}</Badge>;
}

function getFileIcon(mediaType: string | null) {
  if (!mediaType) return <File size={18} className="text-slate-400" />;
  if (mediaType === "application/pdf") return <FileText size={18} className="text-red-400" />;
  if (mediaType.startsWith("image/")) return <File size={18} className="text-blue-400" />;
  return <File size={18} className="text-slate-400" />;
}

function UploadDropzone({
  onFiles,
  isUploading,
}: {
  onFiles: (files: File[]) => void;
  isUploading: boolean;
}) {
  const [isDragging, setIsDragging] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragging(false);
      const files = Array.from(e.dataTransfer.files);
      onFiles(files);
    },
    [onFiles],
  );

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setIsDragging(true);
      }}
      onDragLeave={() => setIsDragging(false)}
      onDrop={handleDrop}
      className={cn(
        "relative flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-10 text-center transition-colors",
        isDragging
          ? "border-blue-400 bg-blue-50"
          : "border-slate-200 bg-white hover:border-blue-300 hover:bg-slate-50",
      )}
    >
      <input
        ref={fileRef}
        type="file"
        multiple
        accept=".pdf,.jpg,.jpeg,.png,.txt,.docx,.eml"
        className="absolute inset-0 opacity-0 cursor-pointer"
        onChange={(e) => {
          onFiles(Array.from(e.target.files ?? []));
          e.target.value = "";
        }}
        disabled={isUploading}
      />
      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-blue-50 border border-blue-100 mb-4">
        <Upload size={22} className="text-blue-500" />
      </div>
      <p className="text-sm font-medium text-slate-900 mb-1">
        Drop files here, or click to browse
      </p>
      <p className="text-xs text-slate-500">
        PDF, JPEG, PNG, DOCX, EML, TXT — up to 25 MB each
      </p>
      {isUploading && (
        <div className="mt-4 flex items-center gap-2 text-xs text-blue-600">
          <LoadingSpinner size="sm" /> Uploading…
        </div>
      )}
    </div>
  );
}

type UploadState = {
  file: File;
  status: "pending" | "uploading" | "done" | "error";
  error?: string;
};

export default function DocumentsPage({
  params,
}: {
  params: Promise<{ caseId: string }>;
}) {
  const { caseId } = use(params);
  const queryClient = useQueryClient();
  const toast = useToast();
  const [uploadQueue, setUploadQueue] = useState<UploadState[]>([]);
  const [isUploading, setIsUploading] = useState(false);

  const { data: docs, isLoading, error } = useQuery({
    queryKey: ["documents", caseId],
    queryFn: () =>
      USE_MOCKS
        ? Promise.resolve(MOCK_DOCUMENTS.filter((d) => d.case_id === caseId || caseId === "case_mock_001"))
        : docsApi.list(caseId),
    refetchInterval: (query) => {
      const data = query.state.data as Document[] | undefined;
      const hasProcessing = data?.some(
        (d) => d.status === "processing" || d.status === "accepted" || d.status === "quarantined",
      );
      return hasProcessing ? 3000 : false;
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (docId: string) =>
      USE_MOCKS ? Promise.resolve() : docsApi.delete(caseId, docId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents", caseId] });
      toast.success("Document removed.");
    },
    onError: (err) => {
      toast.error(
        err instanceof ApiClientError ? err.message : "Failed to remove document.",
      );
    },
  });

  const handleFiles = async (files: File[]) => {
    const validFiles: File[] = [];
    for (const f of files) {
      const mediaType = resolveFileMediaType(f);
      if (!ACCEPTED_TYPES.includes(mediaType)) {
        toast.error(`"${f.name}" is not a supported file type.`);
        continue;
      }
      if (f.size === 0) {
        toast.error(`"${f.name}" is empty.`);
        continue;
      }
      if (f.size > MAX_SIZE_BYTES) {
        toast.error(`"${f.name}" exceeds the 25 MB size limit.`);
        continue;
      }
      validFiles.push(f);
    }

    if (validFiles.length === 0) return;

    setIsUploading(true);
    const queue: UploadState[] = validFiles.map((f) => ({
      file: f,
      status: "pending",
    }));
    setUploadQueue(queue);

    for (let i = 0; i < validFiles.length; i++) {
      const file = validFiles[i];

      setUploadQueue((q) =>
        q.map((u, idx) => (idx === i ? { ...u, status: "uploading" } : u)),
      );

      if (USE_MOCKS) {
        // simulate upload in dev
        await new Promise((r) => setTimeout(r, 800));
        setUploadQueue((q) =>
          q.map((u, idx) => (idx === i ? { ...u, status: "done" } : u)),
        );
        continue;
      }

      try {
        const mediaType = resolveFileMediaType(file);
        const intent = await docsApi.createUploadIntent(caseId, {
          filename: file.name,
          content_type: mediaType,
          size_bytes: file.size,
        });

        await docsApi.uploadToSignedUrl(
          intent.upload_url,
          file,
          { "Content-Type": mediaType, ...intent.required_headers },
        );
        await docsApi.completeUpload(caseId, intent.document_id);

        setUploadQueue((q) =>
          q.map((u, idx) => (idx === i ? { ...u, status: "done" } : u)),
        );
      } catch (err) {
        const msg =
          err instanceof ApiClientError ? err.message : "Upload failed";
        setUploadQueue((q) =>
          q.map((u, idx) =>
            idx === i ? { ...u, status: "error", error: msg } : u,
          ),
        );
      }
    }

    setIsUploading(false);
    queryClient.invalidateQueries({ queryKey: ["documents", caseId] });
    setTimeout(() => setUploadQueue([]), 3000);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Documents</h1>
        <p className="text-sm text-slate-500 mt-1">
          Upload invoices, warranty documents, emails, service reports, and photos.
        </p>
      </div>

      <UploadDropzone onFiles={handleFiles} isUploading={isUploading} />

      {/* Upload progress */}
      {uploadQueue.length > 0 && (
        <div className="rounded-lg border border-slate-200 bg-white divide-y divide-slate-100">
          {uploadQueue.map(({ file, status, error }, i) => (
            <div key={i} className="flex items-center gap-3 px-4 py-3">
              {getFileIcon(file.type)}
              <div className="flex-1 min-w-0">
                <p className="text-sm text-slate-900 truncate">{file.name}</p>
                <p className="text-xs text-slate-500">{formatBytes(file.size)}</p>
              </div>
              {status === "uploading" && <LoadingSpinner size="sm" />}
              {status === "done" && (
                <CheckCircle2 size={16} className="text-green-500" />
              )}
              {status === "error" && (
                <span className="text-xs text-red-600">{error}</span>
              )}
            </div>
          ))}
        </div>
      )}

      {/* File validation hints */}
      <Alert variant="info">
        <strong>Accepted formats:</strong> PDF, JPEG, PNG, plain text — up to
        25 MB each. Password-protected PDFs cannot be processed; remove the
        password before uploading. Documents are scanned before extraction.
      </Alert>

      {isLoading && (
        <div className="flex items-center justify-center py-12">
          <LoadingSpinner size="lg" />
        </div>
      )}

      {error && (
        <Alert variant="error">Failed to load documents. Please refresh.</Alert>
      )}

      {!isLoading && !error && (
        <div>
          <h2 className="text-sm font-semibold text-slate-700 mb-3">
            Uploaded documents {docs && docs.length > 0 ? `(${docs.length})` : ""}
          </h2>

          {(!docs || docs.length === 0) && (
            <div className="flex flex-col items-center justify-center py-12 text-center rounded-lg border border-dashed border-slate-200">
              <FileText size={28} className="text-slate-300 mb-3" />
              <p className="text-sm text-slate-500">
                No documents uploaded yet. Add your first evidence file above.
              </p>
            </div>
          )}

          {docs && docs.length > 0 && (
            <div className="rounded-lg border border-slate-200 bg-white divide-y divide-slate-100">
              {docs.map((doc) => (
                <div key={doc.id} className="flex items-center gap-3 px-4 py-4">
                  {getFileIcon(doc.detected_media_type)}
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-slate-900 truncate">
                      {doc.original_filename}
                    </p>
                    <div className="flex items-center gap-2 mt-0.5">
                      <span className="text-xs text-slate-500">
                        {formatBytes(doc.size_bytes)}
                      </span>
                      <span className="text-xs text-slate-300">·</span>
                      <span className="text-xs text-slate-500">
                        {formatDateShort(doc.uploaded_at)}
                      </span>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    {docStatusBadge(doc.status)}
                    {(doc.status === "processing" ||
                      doc.status === "accepted") && (
                      <RefreshCw
                        size={13}
                        className="text-slate-400 animate-spin"
                      />
                    )}
                    {doc.status !== "deleted" &&
                      doc.status !== "deletion_pending" && (
                        <button
                          onClick={() => deleteMutation.mutate(doc.id)}
                          disabled={deleteMutation.isPending}
                          className="p-1.5 text-slate-400 hover:text-red-500 transition-colors rounded"
                          aria-label="Delete document"
                        >
                          <Trash2 size={15} />
                        </button>
                      )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

