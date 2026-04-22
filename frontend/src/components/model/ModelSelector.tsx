"use client";

import { useEffect, useState } from "react";
import { ChevronDown, Bot, Brain, Filter } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { useApp } from "@/lib/store";
import { ModelType } from "@/lib/types";
import { cn } from "@/lib/utils";

interface ModelSelectorProps {
  modelType?: ModelType;
  compact?: boolean;
  className?: string;
}

const modelTypeIcons = {
  llm: Bot,
  embedding: Brain,
  rerank: Filter,
};

const modelTypeLabels = {
  llm: "对话模型",
  embedding: "嵌入模型",
  rerank: "重排序模型",
};

export function ModelSelector({
  modelType = "llm",
  compact = false,
  className,
}: ModelSelectorProps) {
  const {
    modelConfigs,
    setCurrentModel,
    loadModelConfigs,
  } = useApp();

  const [isOpen, setIsOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  // 获取当前模型列表和选中项
  const models =
    modelType === "llm"
      ? modelConfigs.llmModels
      : modelType === "embedding"
      ? modelConfigs.embeddingModels
      : modelConfigs.rerankModels;

  const currentModelId =
    modelType === "llm"
      ? modelConfigs.currentLLMModelId
      : modelType === "embedding"
      ? modelConfigs.currentEmbeddingModelId
      : modelConfigs.currentRerankModelId;

  const currentModel = models.find((m) => m.id === currentModelId);

  // 初始加载
  useEffect(() => {
    if (modelConfigs.llmModels.length === 0 && !modelConfigs.isLoading) {
      loadModelConfigs();
    }
  }, [loadModelConfigs, modelConfigs.llmModels.length, modelConfigs.isLoading]);

  const handleSelect = async (modelId: string) => {
    if (modelId === currentModelId) {
      setIsOpen(false);
      return;
    }

    setIsLoading(true);
    try {
      await setCurrentModel(modelType, modelId);
    } finally {
      setIsLoading(false);
      setIsOpen(false);
    }
  };

  const Icon = modelTypeIcons[modelType];

  if (compact) {
    return (
      <TooltipProvider>
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              variant="ghost"
              size="sm"
              className={cn(
                "h-8 px-2 text-xs gap-1.5",
                className
              )}
              onClick={() => setIsOpen(!isOpen)}
              disabled={isLoading}
            >
              <Icon className="h-3.5 w-3.5" />
              <span className="max-w-[80px] truncate">
                {currentModel?.name || "选择模型"}
              </span>
              <ChevronDown className="h-3 w-3 opacity-50" />
            </Button>
          </TooltipTrigger>
          <TooltipContent>
            <p>{modelTypeLabels[modelType]}</p>
          </TooltipContent>
        </Tooltip>
      </TooltipProvider>
    );
  }

  return (
    <div className={cn("relative", className)}>
      <Button
        variant="outline"
        className="w-full justify-between h-10 px-3"
        onClick={() => setIsOpen(!isOpen)}
        disabled={isLoading}
      >
        <div className="flex items-center gap-2 min-w-0">
          <Icon className="h-4 w-4 shrink-0 text-muted-foreground" />
          <div className="flex flex-col items-start min-w-0">
            <span className="text-xs text-muted-foreground leading-none">
              {modelTypeLabels[modelType]}
            </span>
            <span className="text-sm font-medium truncate max-w-[180px]">
              {currentModel?.name || "选择模型"}
            </span>
          </div>
        </div>
        <ChevronDown
          className={cn(
            "h-4 w-4 shrink-0 text-muted-foreground transition-transform duration-200",
            isOpen && "rotate-180"
          )}
        />
      </Button>

      {isOpen && (
        <>
          <div
            className="fixed inset-0 z-40"
            onClick={() => setIsOpen(false)}
          />
          <div className="absolute top-full left-0 right-0 mt-1 bg-popover border rounded-lg shadow-lg z-50 overflow-hidden">
            <div className="max-h-[280px] overflow-auto py-1">
              {models.length === 0 ? (
                <div className="px-3 py-4 text-sm text-muted-foreground text-center">
                  暂无可用模型
                </div>
              ) : (
                models.map((model) => (
                  <button
                    key={model.id}
                    onClick={() => handleSelect(model.id)}
                    className={cn(
                      "w-full px-3 py-2.5 text-left hover:bg-accent transition-colors flex items-center gap-2",
                      model.id === currentModelId && "bg-accent/50"
                    )}
                  >
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-sm truncate">
                          {model.name}
                        </span>
                        {model.is_default && (
                          <span className="text-[10px] px-1.5 py-0.5 bg-primary/10 text-primary rounded-full shrink-0">
                            默认
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-muted-foreground truncate">
                        {model.model}
                      </p>
                    </div>
                    {model.id === currentModelId && (
                      <div className="w-2 h-2 rounded-full bg-primary shrink-0" />
                    )}
                  </button>
                ))
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
