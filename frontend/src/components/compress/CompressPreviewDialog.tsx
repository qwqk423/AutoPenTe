"use client";

import { useState } from "react";
import { X, Download, Eye, FileArchive } from "lucide-react";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { cn } from "@/lib/utils";

interface FileItem {
  id: string;
  name: string;
  size: string;
  type: string;
}

interface CompressPreviewDialogProps {
  open?: boolean;
  onOpenChange?: (open: boolean) => void;
  files?: FileItem[];
  onDownload?: () => void;
}

export function CompressPreviewDialog({
  open,
  onOpenChange,
  files = [],
  onDownload,
}: CompressPreviewDialogProps) {
  const [selectedFile, setSelectedFile] = useState<string | null>(null);

  // 示例文件数据
  const defaultFiles: FileItem[] = [
    { id: "1", name: "report.pdf", size: "2.4 MB", type: "application/pdf" },
    { id: "2", name: "evidence.zip", size: "15.8 MB", type: "application/zip" },
    { id: "3", name: "screenshots.png", size: "1.2 MB", type: "image/png" },
  ];

  const displayFiles = files.length > 0 ? files : defaultFiles;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <FileArchive className="h-5 w-5" />
            压缩包预览
          </DialogTitle>
        </DialogHeader>

        <div className="grid grid-cols-[1fr,300px] gap-4 h-[400px]">
          {/* 文件列表 */}
          <ScrollArea className="border rounded-md">
            <div className="p-2 space-y-1">
              {displayFiles.map((file) => (
                <button
                  key={file.id}
                  onClick={() => setSelectedFile(file.id)}
                  className={cn(
                    "w-full flex items-center justify-between p-2 rounded-md text-left transition-colors",
                    selectedFile === file.id
                      ? "bg-accent"
                      : "hover:bg-muted"
                  )}
                >
                  <div className="flex items-center gap-2">
                    <Eye className="h-4 w-4 text-muted-foreground" />
                    <span className="text-sm truncate">{file.name}</span>
                  </div>
                  <span className="text-xs text-muted-foreground">{file.size}</span>
                </button>
              ))}
            </div>
          </ScrollArea>

          {/* 文件预览 */}
          <div className="border rounded-md p-4 flex flex-col">
            {selectedFile ? (
              <>
                <div className="flex-1 flex items-center justify-center bg-muted/50 rounded-md mb-4">
                  <span className="text-muted-foreground text-sm">
                    文件预览区域
                  </span>
                </div>
                <div className="text-sm">
                  <p className="font-medium">{displayFiles.find(f => f.id === selectedFile)?.name}</p>
                  <p className="text-muted-foreground">
                    {displayFiles.find(f => f.id === selectedFile)?.size}
                  </p>
                </div>
              </>
            ) : (
              <div className="flex-1 flex items-center justify-center text-muted-foreground text-sm">
                选择一个文件查看预览
              </div>
            )}
          </div>
        </div>

        <div className="flex justify-end gap-2">
          <Button variant="outline" onClick={() => onOpenChange?.(false)}>
            关闭
          </Button>
          {onDownload && (
            <Button onClick={onDownload} className="gap-2">
              <Download className="h-4 w-4" />
              下载全部
            </Button>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}

export default CompressPreviewDialog;
