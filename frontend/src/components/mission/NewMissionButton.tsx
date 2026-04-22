"use client";

import { useState } from "react";
import { useApp } from "@/lib/store";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Plus, Target, Loader2, Users, Clock } from "lucide-react";

interface NewMissionButtonProps {
  variant?: "default" | "outline" | "ghost";
  size?: "default" | "sm" | "lg" | "icon";
  className?: string;
}

export function NewMissionButton({ 
  variant = "default", 
  size = "default",
  className 
}: NewMissionButtonProps) {
  const [open, setOpen] = useState(false);
  const [target, setTarget] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const { createMission, missions } = useApp();

  const runningMissions = missions.filter(m => m.state === 'RUNNING' || m.state === 'CLEANING_UP');
  const pendingMissions = missions.filter(m => m.state === 'PENDING');
  const runningCount = runningMissions.length;
  const queueLength = pendingMissions.length;
  const maxConcurrent = 3;
  const canCreateNew = runningCount < maxConcurrent;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!target.trim() || isSubmitting) return;

    setIsSubmitting(true);
    const missionId = await createMission(target.trim());
    setIsSubmitting(false);

    if (missionId) {
      setTarget("");
      setOpen(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button 
          variant={variant} 
          size={size}
          className={className}
          disabled={!canCreateNew}
        >
          <Plus className="w-4 h-4 mr-2" />
          <div className="flex items-center gap-2">
            <span>新建任务</span>
            <span className="text-xs opacity-70 flex items-center gap-1">
              <Users className="w-3 h-3" />
              {runningCount}/{maxConcurrent}
              {queueLength > 0 && (
                <>
                  <Clock className="w-3 h-3 ml-1" />
                  {queueLength}
                </>
              )}
            </span>
          </div>
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-[425px]">
        <form onSubmit={handleSubmit}>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Target className="w-5 h-5 text-primary" />
              新建渗透测试任务
            </DialogTitle>
            <DialogDescription>
              输入目标地址开始新的渗透测试任务。系统支持最多 3 个并发任务。
            </DialogDescription>
          </DialogHeader>
          
          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label htmlFor="target" className="text-sm font-medium">
                目标地址
              </Label>
              <Input
                id="target"
                placeholder="例如: http://example.com 或 192.168.1.1"
                value={target}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setTarget(e.target.value)}
                className="col-span-3"
                autoFocus
              />
              <p className="text-xs text-muted-foreground">
                支持 URL、IP 地址或域名格式
              </p>
            </div>
            
            {/* 当前任务状态提示 */}
            {(runningCount > 0 || queueLength > 0) && (
              <div className="text-xs text-muted-foreground bg-muted p-3 rounded-lg space-y-2">
                <div className="flex items-center justify-between">
                  <span className="flex items-center gap-1.5">
                    <Users className="w-3.5 h-3.5" />
                    正在执行
                  </span>
                  <span className="font-medium">{runningCount}/{maxConcurrent}</span>
                </div>
                {queueLength > 0 && (
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-1.5">
                      <Clock className="w-3.5 h-3.5" />
                      队列等待
                    </span>
                    <span className="font-medium">{queueLength}</span>
                  </div>
                )}
                {runningCount >= maxConcurrent && (
                  <p className="text-orange-500 pt-1 border-t border-border">
                    已达到最大并发数，新任务将进入队列等待
                  </p>
                )}
              </div>
            )}
          </div>

          <DialogFooter>
            <Button 
              type="button" 
              variant="outline" 
              onClick={() => setOpen(false)}
              disabled={isSubmitting}
            >
              取消
            </Button>
            <Button 
              type="submit" 
              disabled={!target.trim() || isSubmitting}
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  创建中...
                </>
              ) : (
                <>
                  <Plus className="w-4 h-4 mr-2" />
                  创建任务
                </>
              )}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
