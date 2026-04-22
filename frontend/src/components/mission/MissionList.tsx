"use client";

import { useApp } from "@/lib/store";
import { MissionStatusBadge } from "./MissionStatusBadge";
import { Progress } from "@/components/ui/progress";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { XCircle, Play, Pause, CheckCircle, AlertCircle } from "lucide-react";
import { formatDistanceToNow } from "@/lib/utils";
import { Mission } from "@/lib/types";

interface MissionListProps {
  onMissionSelect?: (missionId: string) => void;
}

function MissionItem({ mission, isActive, onSelect, onCancel }: { 
  mission: Mission; 
  isActive: boolean; 
  onSelect: () => void;
  onCancel: () => void;
}) {
  const isRunning = mission.state === 'RUNNING' || mission.state === 'CLEANING_UP';
  const isPending = mission.state === 'PENDING';
  const isPausable = mission.state === 'PENDING' || mission.state === 'RUNNING';
  
  const getStateIcon = () => {
    switch (mission.state) {
      case 'PENDING':
        return <div className="w-2 h-2 rounded-full bg-yellow-500" />;
      case 'RUNNING':
        return <div className="w-2 h-2 rounded-full bg-blue-500 animate-pulse" />;
      case 'CLEANING_UP':
        return <div className="w-2 h-2 rounded-full bg-orange-500 animate-pulse" />;
      case 'COMPLETED':
        return <CheckCircle className="w-4 h-4 text-green-500" />;
      case 'FAILED':
        return <AlertCircle className="w-4 h-4 text-red-500" />;
      case 'CANCELLED':
        return <Pause className="w-4 h-4 text-gray-500" />;
      default:
        return <div className="w-2 h-2 rounded-full bg-gray-500" />;
    }
  };

  return (
    <div
      onClick={onSelect}
      className={`
        group relative p-3 rounded-xl cursor-pointer transition-all duration-200
        border ${isActive 
          ? 'bg-blue-50 border-blue-200 shadow-sm dark:bg-blue-900/20 dark:border-blue-800' 
          : 'bg-card border-border hover:border-primary/30 hover:bg-muted/50'
        }
      `}
    >
      {/* 头部：目标和状态 */}
      <div className="flex items-start justify-between gap-2 mb-2">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            {getStateIcon()}
            <h4 className="font-medium text-sm truncate text-foreground">
              {mission.target}
            </h4>
          </div>
          <p className="text-xs text-muted-foreground mt-1">
            {mission.createdAt ? formatDistanceToNow(new Date(mission.createdAt)) : '刚刚'} 创建
          </p>
        </div>
        <MissionStatusBadge state={mission.state} />
      </div>

      {/* 进度条 */}
      {(isRunning || mission.progress > 0) && (
        <div className="space-y-1 mb-2">
          <Progress 
            value={mission.progress} 
            className="h-1.5"
          />
          <p className="text-xs text-muted-foreground text-right">
            {mission.progress}%
          </p>
        </div>
      )}

      {/* 队列等待提示 */}
      {isPending && (
        <div className="text-xs text-yellow-600 dark:text-yellow-400 mb-2 flex items-center gap-1">
          <div className="w-1.5 h-1.5 rounded-full bg-yellow-500" />
          等待执行中...
        </div>
      )}

      {/* 错误信息 */}
      {mission.state === 'FAILED' && mission.errorMessage && (
        <div className="text-xs text-red-600 dark:text-red-400 mb-2 bg-red-50 dark:bg-red-900/20 p-2 rounded border border-red-200 dark:border-red-800">
          <div className="flex items-start gap-1.5">
            <AlertCircle className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" />
            <span className="break-all">{mission.errorMessage}</span>
          </div>
        </div>
      )}

      {/* 操作按钮 */}
      {isPausable && (
        <div className="flex justify-end opacity-0 group-hover:opacity-100 transition-opacity">
          <Button
            variant="ghost"
            size="sm"
            onClick={(e) => {
              e.stopPropagation();
              onCancel();
            }}
            className="h-7 px-2 text-xs text-destructive hover:text-destructive hover:bg-destructive/10"
          >
            <XCircle className="w-3.5 h-3.5 mr-1" />
            取消
          </Button>
        </div>
      )}
    </div>
  );
}

export function MissionList({ onMissionSelect }: MissionListProps) {
  const { missions, activeMissionId, setActiveMission, cancelMission, removeMission } = useApp();

  const handleSelect = (missionId: string) => {
    setActiveMission(missionId);
    onMissionSelect?.(missionId);
  };

  const handleCancel = async (missionId: string) => {
    const success = await cancelMission(missionId);
    if (success) {
      // 延迟移除已取消的任务
      setTimeout(() => {
        removeMission(missionId);
      }, 2000);
    }
  };

  // 按状态排序：PENDING > RUNNING > CLEANING_UP > 其他
  const sortedMissions = [...missions].sort((a, b) => {
    const order = { PENDING: 0, RUNNING: 1, CLEANING_UP: 2, COMPLETED: 3, FAILED: 4, CANCELLED: 5 };
    return order[a.state] - order[b.state];
  });

  return (
    <ScrollArea className="h-full">
      <div className="p-3 space-y-2">
        {sortedMissions.length === 0 ? (
          <div className="text-center py-8 text-muted-foreground">
            <div className="w-12 h-12 mx-auto mb-3 rounded-full bg-muted flex items-center justify-center">
              <Play className="w-5 h-5 text-muted-foreground" />
            </div>
            <p className="text-sm font-medium">暂无任务</p>
            <p className="text-xs mt-1 opacity-70">点击上方按钮创建新任务</p>
          </div>
        ) : (
          sortedMissions.map((mission) => (
            <MissionItem
              key={mission.id}
              mission={mission}
              isActive={activeMissionId === mission.id}
              onSelect={() => handleSelect(mission.id)}
              onCancel={() => handleCancel(mission.id)}
            />
          ))
        )}
      </div>
    </ScrollArea>
  );
}
