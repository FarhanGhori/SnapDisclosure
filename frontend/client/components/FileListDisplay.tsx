import { useState, KeyboardEvent } from "react";
import { FileInfo } from "@shared/api";
import { cn } from "@/lib/utils";

interface FileListDisplayProps {
  files: FileInfo[];
  className?: string;
  onClose?: () => void;
}

const FILE_ICONS: Record<string, string> = {
  pdf: "PDF",
  txt: "TXT",
  doc: "DOC",
  docx: "DOC",
  xls: "XLS",
  xlsx: "XLS",
  csv: "CSV",
  jpg: "IMG",
  jpeg: "IMG",
  png: "IMG",
  gif: "IMG",
  zip: "ZIP",
  json: "JSON",
  xml: "XML",
  html: "HTML",
  css: "CSS",
  js: "JS",
  ts: "TS",
  py: "PY",
};

function getFileIcon(fileName: string): string {
  const ext = fileName.split(".").pop()?.toLowerCase() || "";
  return FILE_ICONS[ext] || "FILE";
}

function hasExtendedContent(file: FileInfo): boolean {
  return Boolean(file.fullSummary && file.fullSummary.trim()) || Boolean(file.summary && file.summary.length);
}

export default function FileListDisplay({
  files,
  className,
  onClose,
}: FileListDisplayProps) {
  const fileCount = files.length;
  const [selectedFile, setSelectedFile] = useState<FileInfo | null>(null);

  const handleCardClick = (file: FileInfo) => {
    if (hasExtendedContent(file)) {
      setSelectedFile(file);
    }
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLElement>, file: FileInfo) => {
    if ((event.key === "Enter" || event.key === " ") && hasExtendedContent(file)) {
      event.preventDefault();
      setSelectedFile(file);
    }
  };

  const closeModal = () => setSelectedFile(null);

  return (
    <div className={cn("w-full", className)}>
      <div className="rounded-3xl bg-[#f5ebe5] p-8 border border-[#f1ded4] shadow-[0px_30px_60px_-20px_rgba(17,12,5,0.35)]">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mb-8">
          <div>
            <p className="uppercase tracking-[0.24em] text-xs text-[#ba8f76]">
              Extracted Archive
            </p>
            <h3 className="text-[#1a1108] text-2xl font-semibold mt-2">
              Go from zipped folders to clear insight. Fast.
            </h3>
            <p className="text-[#6f5342] text-sm mt-2">
              {fileCount} {fileCount === 1 ? "file" : "files"}
            </p>
          </div>
          {onClose && (
            <button
              onClick={onClose}
              className="self-start md:self-center px-4 py-2 text-sm font-semibold text-white rounded-full bg-gradient-to-r from-[#f9a66a] to-[#f46c3a] shadow-lg hover:from-[#fbb483] hover:to-[#f77d4c] transition-colors"
            >
              Upload Another
            </button>
          )}
        </div>

        {files.length === 0 ? (
          <div className="py-12 text-center text-[#6f5342]">
            No files found in the archive.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
            {files.map((file, index) => {
              const key = file.path || `${file.name}-${index}`;
              const interactive = hasExtendedContent(file);

              return (
                <article
                  key={key}
                  role={interactive ? "button" : undefined}
                  tabIndex={interactive ? 0 : -1}
                  onClick={() => handleCardClick(file)}
                  onKeyDown={(event) => handleKeyDown(event, file)}
                  className={cn(
                    "group relative rounded-[32px] border border-[#f1ded4] bg-[#fdf7f3] px-6 pt-6 pb-8 shadow-[0px_24px_50px_-30px_rgba(29,17,6,0.55)] transition-transform duration-300",
                    interactive
                      ? "hover:-translate-y-1 hover:shadow-[0px_40px_70px_-35px_rgba(29,17,6,0.55)] cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:ring-[#f9a66a] focus-visible:ring-offset-[#fdf7f3]"
                      : "cursor-default"
                  )}
                >
                  <div className="flex items-center gap-2 text-[#e6b18b] text-xs uppercase tracking-[0.24em] mb-4">
                    <span className="text-xs font-semibold">FILE</span>
                    {getFileIcon(file.name)}
                  </div>
                  <h4 className="text-[#21140b] text-lg font-semibold leading-snug mb-3 line-clamp-2">
                    {file.title || file.name}
                  </h4>
                  {file.summary && file.summary.length > 0 ? (
                    <ul className="text-[#7a5a47] text-sm leading-relaxed space-y-2">
                      {file.summary.map((point, pointIndex) => (
                        <li key={pointIndex} className="flex gap-2">
                          <span className="mt-1 text-xs">-</span>
                          <span className="line-clamp-3">{point}</span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-[#7a5a47] text-sm leading-relaxed line-clamp-4">
                      {file.path || "-"}
                    </p>
                  )}
                  <div className="mt-6 flex items-center justify-between text-xs text-[#b9927a]">
                    <span className="truncate pr-2">{file.name}</span>
                    <span>#{index + 1}</span>
                  </div>
                  {interactive && (
                    <span className="absolute right-6 bottom-6 text-xs font-semibold text-[#d19a76] opacity-0 group-hover:opacity-100 transition-opacity">
                      View details -&gt;
                    </span>
                  )}
                </article>
              );
            })}
          </div>
        )}
      </div>

      {selectedFile && (
        <div
          className="fixed inset-0 z-40 flex items-center justify-center bg-[rgba(23,16,10,0.6)] backdrop-blur-sm px-4 py-10"
          onClick={closeModal}
        >
          <div
            className="relative w-full max-w-3xl rounded-[40px] bg-[#2f2932] text-[#f7f3ed] shadow-[0_45px_90px_rgba(10,6,4,0.65)] overflow-hidden"
            onClick={(event) => event.stopPropagation()}
          >
            <button
              onClick={closeModal}
              className="absolute top-5 right-5 inline-flex items-center justify-center rounded-full border border-[#66545a] text-xs uppercase tracking-[0.24em] px-4 py-2 text-[#f7c29c] hover:bg-[#3a3440] transition-colors"
            >
              Close
            </button>

            <div className="px-10 py-12 space-y-6 max-h-[70vh] overflow-y-auto">
              <div className="flex items-center gap-3 text-xs uppercase tracking-[0.3em] text-[#f6c29b]">
                <span>File Insight</span>
              </div>
              <h3 className="text-3xl font-semibold leading-tight text-[#fdf8f2]">
                {selectedFile.title || selectedFile.name}
              </h3>
              <p className="text-xs uppercase tracking-[0.24em] text-[#cba48a]">
                {selectedFile.name}
              </p>
              {selectedFile.fullSummary ? (
                <p className="whitespace-pre-wrap leading-relaxed text-[#f7f3ed]/90">
                  {selectedFile.fullSummary}
                </p>
              ) : selectedFile.summary && selectedFile.summary.length > 0 ? (
                <ul className="space-y-3 text-[#f7f3ed]/90 leading-relaxed">
                  {selectedFile.summary.map((point, index) => (
                    <li key={index} className="flex gap-3">
                      <span className="mt-1 text-xs">-</span>
                      <span>{point}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="leading-relaxed text-[#f7f3ed]/80">
                  No additional summary available for this file.
                </p>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
