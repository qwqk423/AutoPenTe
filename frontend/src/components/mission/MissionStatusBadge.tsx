"use client";

import { Badge } from "@/components/ui/badge";
import { MissionState } from "@/lib/types";

interface MissionStatusBadgeProps {
  state: MissionState;
}

const stateConfig: Record<MissionState, { label: string; variant: "default" | "secondary" | "destructive" | "outline" | "success" }> = {
  PENDING: { label: "队列中", variant: "outline" },
  RUNNING: { label: "运行中", variant: "default" },
  CLEANING_UP: { label: "清理中", variant: "outline" },
  COMPLETED: { label: "已完成", variant: "success" },
  FAILED: { label: "失败", variant: "destructive" },
  CANCELLED: { label: "已取消", variant: "secondary" },
};

export function MissionStatusBadge({ state }: MissionStatusBadgeProps) {
  const config = stateConfig[state] || { label: state, variant: "outline" };
  
  return (
    <Badge 
      variant={config.variant}
      className={`
        text-xs font-medium px-2 py-0.5
        ${state === 'PENDING' && 'bg-yellow-100 text-yellow-800 border-yellow-200 dark:bg-yellow-900/30 dark:text-yellow-400 dark:border-yellow-800'}
        ${state === 'RUNNING' && 'bg-blue-100 text-blue-800 border-blue-200 dark:bg-blue-900/30 dark:text-blue-400 dark:border-blue-800'}
        ${state === 'CLEANING_UP' && 'bg-orange-100 text-orange-800 border-orange-200 dark:bg-orange-900/30 dark:text-orange-400 dark:border-orange-800'}
        ${state === 'COMPLETED' && 'bg-green-100 text-green-800 border-green-200 dark:bg-green-900/30 dark:text-green-400 dark:border-green-800'}
        ${state === 'FAILED' && 'bg-red-100 text-red-800 border-red-200 dark:bg-red-900/30 dark:text-red-400 dark:border-red-800'}
        ${state === 'CANCELLED' && 'bg-gray-100 text-gray-800 border-gray-200 dark:bg-gray-800 dark:text-gray-400 dark:border-gray-700'}
      `}
    >
      {config.label}
    </Badge>
  );
}
