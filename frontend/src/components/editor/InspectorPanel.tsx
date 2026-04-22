"use client";

import { useState, useEffect, useCallback } from "react";
import {
  ChevronRight, Info, AlertCircle, CheckCircle,
  Settings, Wrench, RefreshCw, Terminal, ChevronLeft, PanelRight
} from "lucide-react";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { useApp } from "@/lib/store";
import { ConfigPanel } from "@/components/model/ConfigPanel";
import { listSkills } from "@/lib/api";
import { Skill } from "@/lib/types";
import { getLogger } from "@/lib/logger";

const logger = getLogger('InspectorPanel');

interface InspectorItem {
  id: string;
  label: string;
  value: string | React.ReactNode;
  type?: "info" | "warning" | "error" | "success";
}

interface InspectorSection {
  id: string;
  title: string;
  items: InspectorItem[];
}

interface InspectorPanelProps {
  className?: string;
  width?: number;
  onClose?: () => void;
  onCollapse?: () => void;
}

const tabs = [
  { id: "skills" as const, label: "技能", icon: Wrench },
  { id: "settings" as const, label: "设置", icon: Settings },
];

// ==================== SkillsPanel 组件 ====================
function SkillsPanel() {
  const [skills, setSkills] = useState<Skill[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedSkill, setSelectedSkill] = useState<Skill | null>(null);

  const loadSkills = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await listSkills();
      setSkills(data);
      logger.info(`加载了 ${data.length} 个技能`);
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : '加载失败';
      setError(errorMsg);
      logger.error('加载技能失败', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSkills();
  }, [loadSkills]);

  if (selectedSkill) {
    return (
      <div className="h-full flex flex-col">
        <div className="flex items-center gap-2 p-3 border-b border-border">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setSelectedSkill(null)}
            className="gap-1"
          >
            <ChevronLeft className="h-4 w-4" />
            返回
          </Button>
          <span className="font-medium text-sm">{selectedSkill.name}</span>
        </div>
        <ScrollArea className="flex-1 p-4">
          <div className="space-y-4">
            <div>
              <label className="text-xs text-muted-foreground">名称</label>
              <p className="text-sm font-medium">{selectedSkill.name}</p>
            </div>
            <div>
              <label className="text-xs text-muted-foreground">描述</label>
              <p className="text-sm">{selectedSkill.description}</p>
            </div>
            <div>
              <label className="text-xs text-muted-foreground">路径</label>
              <p className="text-xs font-mono bg-muted/50 p-2 rounded">{selectedSkill.location}</p>
            </div>
          </div>
        </ScrollArea>
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col">
      <div className="flex items-center justify-between p-3 border-b border-border">
        <span className="text-sm font-medium">可用技能 ({skills.length})</span>
        <Button
          variant="ghost"
          size="sm"
          onClick={loadSkills}
          disabled={loading}
        >
          <RefreshCw className={cn("h-4 w-4", loading && "animate-spin")} />
        </Button>
      </div>
      <ScrollArea className="flex-1">
        {error ? (
          <div className="p-4 text-center">
            <AlertCircle className="h-8 w-8 text-red-500 mx-auto mb-2" />
            <p className="text-sm text-red-500">{error}</p>
            <Button variant="outline" size="sm" onClick={loadSkills} className="mt-2">
              重试
            </Button>
          </div>
        ) : skills.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full p-8 text-center">
            <Wrench className="h-12 w-12 text-muted-foreground/50 mb-4" />
            <p className="text-sm text-muted-foreground">暂无可用技能</p>
          </div>
        ) : (
          <div className="p-2 space-y-1">
            {skills.map((skill, index) => (
              <button
                key={index}
                onClick={() => setSelectedSkill(skill)}
                className="w-full text-left p-3 rounded-lg hover:bg-accent/50 transition-colors group"
              >
                <div className="flex items-start gap-3">
                  <div className="mt-0.5 p-1.5 bg-primary/10 rounded-md">
                    <Terminal className="h-4 w-4 text-primary" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium truncate">{skill.name}</p>
                    <p className="text-xs text-muted-foreground line-clamp-2 mt-0.5">
                      {skill.description}
                    </p>
                  </div>
                  <ChevronRight className="h-4 w-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
                </div>
              </button>
            ))}
          </div>
        )}
      </ScrollArea>
    </div>
  );
}

// ==================== 主 InspectorPanel 组件 ====================
export function InspectorPanel({ className, width = 430, onClose, onCollapse }: InspectorPanelProps) {
  const { inspectorTab } = useApp();

  const renderContent = () => {
    switch (inspectorTab) {
      case "settings":
        return <ConfigPanel />;
      case "skills":
        return <SkillsPanel />;
      default:
        return <SkillsPanel />;
    }
  };

  return (
    <div
      className={cn(
        "flex flex-col h-full bg-background border-l border-border",
        className
      )}
      style={{ width }}
    >
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-border">
        <h2 className="text-sm font-semibold">检查器</h2>
        {(onClose || onCollapse) && (
          <button
            onClick={onClose || onCollapse}
            className="w-7 h-7 rounded-lg flex items-center justify-center text-muted-foreground hover:text-foreground hover:bg-muted transition-all duration-200"
            title="收起右侧栏"
          >
            <PanelRight className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* Tabs */}
      <div className="flex border-b border-border">
        {tabs.map(({ id, label, icon: Icon }) => (
          <TabButton
            key={id}
            id={id}
            label={label}
            icon={Icon}
          />
        ))}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-hidden">
        {renderContent()}
      </div>

      {/* Footer */}
      <div className="px-4 py-3 border-t border-border text-xs text-muted-foreground">
        最后更新: {new Date().toLocaleTimeString()}
      </div>
    </div>
  );
}

// Tab 按钮组件
function TabButton({ 
  id, 
  label, 
  icon: Icon 
}: {
  id: 'skills' | 'settings';
  label: string; 
  icon: React.ElementType;
}) {
  const { inspectorTab, setInspectorTab } = useApp();
  
  return (
    <button
      onClick={() => setInspectorTab(id)}
      className={cn(
        "flex-1 flex items-center justify-center gap-1.5 py-2.5 text-sm font-medium transition-colors border-b-2 -mb-[1px]",
        inspectorTab === id
          ? "border-primary text-primary"
          : "border-transparent text-muted-foreground hover:text-foreground"
      )}
    >
      <Icon className="h-4 w-4" />
      <span>{label}</span>
    </button>
  );
}

export default InspectorPanel;
