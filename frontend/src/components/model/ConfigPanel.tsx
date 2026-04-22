"use client";

import { useEffect, useState } from "react";
import { Bot, Brain, Filter, Plus, Settings2, Trash2, TestTube, Star, Check } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { useApp } from "@/lib/store";
import { ModelType, ModelConfig, LLMParams } from "@/lib/types";
import { cn } from "@/lib/utils";

const modelTypeTabs = [
  { type: "llm" as ModelType, label: "对话模型", icon: Bot },
  { type: "embedding" as ModelType, label: "嵌入模型", icon: Brain },
  { type: "rerank" as ModelType, label: "重排序模型", icon: Filter },
];

export function ConfigPanel() {
  const {
    modelConfigs,
    ragMode,
    llmParams,
    toggleRagMode,
    updateLLMParam,
    setShowThinking,
    loadModelConfigs,
    addModelConfig,
    updateModelConfig,
    deleteModelConfig,
    setCurrentModel,
    setDefaultModel,
    testModelConnection,
  } = useApp();

  const [activeTab, setActiveTab] = useState<ModelType>("llm");
  const [isAddDialogOpen, setIsAddDialogOpen] = useState(false);
  const [editingModel, setEditingModel] = useState<ModelConfig | null>(null);
  const [isTesting, setIsTesting] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<{ success: boolean; message: string } | null>(null);

  // 表单状态
  const [formData, setFormData] = useState({
    name: "",
    model: "",
    api_key: "",
    base_url: "",
    is_default: false,
  });

  // 初始加载
  useEffect(() => {
    if (modelConfigs.llmModels.length === 0 && !modelConfigs.isLoading) {
      loadModelConfigs();
    }
  }, [loadModelConfigs, modelConfigs.llmModels.length, modelConfigs.isLoading]);

  // 获取当前标签页的模型列表
  const models =
    activeTab === "llm"
      ? modelConfigs.llmModels
      : activeTab === "embedding"
      ? modelConfigs.embeddingModels
      : modelConfigs.rerankModels;

  const currentModelId =
    activeTab === "llm"
      ? modelConfigs.currentLLMModelId
      : activeTab === "embedding"
      ? modelConfigs.currentEmbeddingModelId
      : modelConfigs.currentRerankModelId;

  const handleAdd = async () => {
    try {
      await addModelConfig(activeTab, formData);
      setIsAddDialogOpen(false);
      resetForm();
    } catch (error) {
      // 错误已在store中处理
    }
  };

  const handleUpdate = async () => {
    if (!editingModel) return;
    try {
      await updateModelConfig(activeTab, editingModel.id, formData);
      setEditingModel(null);
      resetForm();
    } catch (error) {
      // 错误已在store中处理
    }
  };

  const handleDelete = async (modelId: string) => {
    if (!confirm("确定要删除这个模型配置吗？")) return;
    try {
      await deleteModelConfig(activeTab, modelId);
    } catch (error) {
      // 错误已在store中处理
    }
  };

  const handleTest = async (model: ModelConfig) => {
    setIsTesting(model.id);
    setTestResult(null);
    try {
      const result = await testModelConnection(activeTab, {
        model: model.model,
        api_key: model.api_key,
        base_url: model.base_url,
      });
      setTestResult(result);
    } finally {
      setIsTesting(null);
    }
  };

  const openEditDialog = (model: ModelConfig) => {
    setEditingModel(model);
    setFormData({
      name: model.name,
      model: model.model,
      api_key: model.api_key,
      base_url: model.base_url,
      is_default: model.is_default,
    });
  };

  const openAddDialog = () => {
    resetForm();
    setIsAddDialogOpen(true);
  };

  const resetForm = () => {
    setFormData({
      name: "",
      model: "",
      api_key: "",
      base_url: "",
      is_default: false,
    });
  };

  const maskApiKey = (key: string) => {
    if (key.length <= 8) return "****";
    return `${key.slice(0, 4)}...${key.slice(-4)}`;
  };

  return (
    <div className="flex flex-col h-full">
      {/* 模型类型标签页 */}
      <div className="flex border-b">
        {modelTypeTabs.map(({ type, label, icon: Icon }) => (
          <button
            key={type}
            onClick={() => setActiveTab(type)}
            className={cn(
              "flex-1 flex items-center justify-center gap-1.5 py-2.5 text-sm font-medium transition-colors border-b-2 -mb-[2px]",
              activeTab === type
                ? "border-primary text-primary"
                : "border-transparent text-muted-foreground hover:text-foreground"
            )}
          >
            <Icon className="h-4 w-4" />
            <span className="hidden sm:inline">{label}</span>
          </button>
        ))}
      </div>

      <ScrollArea className="flex-1">
        <div className="p-4 space-y-4">
          {/* 添加按钮 */}
          <Button
            variant="outline"
            className="w-full justify-start gap-2"
            onClick={openAddDialog}
          >
            <Plus className="h-4 w-4" />
            添加模型配置
          </Button>

          {/* 模型列表 */}
          <div className="space-y-2">
            {models.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground text-sm">
                暂无模型配置，请添加一个
              </div>
            ) : (
              models.map((model) => (
                <div
                  key={model.id}
                  className={cn(
                    "p-3 rounded-lg border transition-colors",
                    model.id === currentModelId
                      ? "border-primary bg-primary/5"
                      : "border-border hover:border-primary/30"
                  )}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-sm truncate">
                          {model.name}
                        </span>
                        {model.is_default && (
                          <Star className="h-3 w-3 fill-primary text-primary shrink-0" />
                        )}
                        {model.id === currentModelId && (
                          <span className="text-[10px] px-1.5 py-0.5 bg-primary text-primary-foreground rounded-full shrink-0">
                            当前
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-muted-foreground truncate mt-0.5">
                        {model.model}
                      </p>
                      <p className="text-xs text-muted-foreground mt-1">
                        API Key: {maskApiKey(model.api_key)}
                      </p>
                    </div>
                    <div className="flex flex-col gap-1 shrink-0">
                      <div className="flex gap-1">
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-7 w-7"
                          onClick={() => handleTest(model)}
                          disabled={isTesting === model.id}
                          title="测试连接"
                        >
                          <TestTube className="h-3.5 w-3.5" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-7 w-7"
                          onClick={() => openEditDialog(model)}
                          title="编辑"
                        >
                          <Settings2 className="h-3.5 w-3.5" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-7 w-7 hover:text-destructive"
                          onClick={() => handleDelete(model.id)}
                          title="删除"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </Button>
                      </div>
                      <div className="flex gap-1">
                        {model.id !== currentModelId && (
                          <Button
                            variant="ghost"
                            size="sm"
                            className="h-6 text-xs px-2"
                            onClick={() => setCurrentModel(activeTab, model.id)}
                          >
                            <Check className="h-3 w-3 mr-1" />
                            使用
                          </Button>
                        )}
                        {!model.is_default && (
                          <Button
                            variant="ghost"
                            size="sm"
                            className="h-6 text-xs px-2"
                            onClick={() => setDefaultModel(activeTab, model.id)}
                          >
                            <Star className="h-3 w-3 mr-1" />
                            默认
                          </Button>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>

          <Separator />

          {/* RAG 模式开关 */}
          <div className="flex items-center justify-between py-2">
            <div>
              <h4 className="text-sm font-medium">RAG 模式</h4>
              <p className="text-xs text-muted-foreground">启用检索增强生成</p>
            </div>
            <Switch checked={ragMode} onCheckedChange={toggleRagMode} />
          </div>

          <Separator />

          {/* LLM 参数调节 */}
          <div className="space-y-3">
            <h4 className="text-sm font-medium">LLM 参数</h4>
            <ParamSlider
              label="Temperature"
              value={llmParams.temperature}
              min={0}
              max={2}
              step={0.1}
              onChange={(v) => updateLLMParam("temperature", v)}
            />
            <ParamSlider
              label="Top P"
              value={llmParams.top_p}
              min={0}
              max={1}
              step={0.05}
              onChange={(v) => updateLLMParam("top_p", v)}
            />
            <ParamSlider
              label="Max Tokens"
              value={llmParams.max_tokens}
              min={256}
              max={32768}
              step={256}
              onChange={(v) => updateLLMParam("max_tokens", v)}
            />
            <div className="flex items-center justify-between py-2">
              <span className="text-sm">启用思考模式</span>
              <Switch
                checked={llmParams.thinking_enabled}
                onCheckedChange={(checked) => {
                  updateLLMParam("thinking_enabled", checked);
                  setShowThinking(checked);
                }}
              />
            </div>
          </div>
        </div>
      </ScrollArea>

      {/* 添加/编辑模型弹窗 */}
      <Dialog
        open={isAddDialogOpen || !!editingModel}
        onOpenChange={(open) => {
          if (!open) {
            setIsAddDialogOpen(false);
            setEditingModel(null);
            resetForm();
          }
        }}
      >
        <DialogContent className="sm:max-w-[500px]">
          <DialogHeader>
            <DialogTitle>
              {editingModel ? "编辑模型配置" : "添加模型配置"}
            </DialogTitle>
            <DialogDescription>
              配置 {activeTab === "llm" ? "对话" : activeTab === "embedding" ? "嵌入" : "重排序"}{" "}
              模型的连接信息
            </DialogDescription>
          </DialogHeader>

          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label htmlFor="name">显示名称</Label>
              <Input
                id="name"
                placeholder="例如：GPT-4、Claude 3 等"
                value={formData.name}
                onChange={(e) =>
                  setFormData({ ...formData, name: e.target.value })
                }
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="model">模型 ID</Label>
              <Input
                id="model"
                placeholder="例如：gpt-4、claude-3-opus 等"
                value={formData.model}
                onChange={(e) =>
                  setFormData({ ...formData, model: e.target.value })
                }
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="api_key">API Key</Label>
              <Input
                id="api_key"
                type="password"
                placeholder="sk-..."
                value={formData.api_key}
                onChange={(e) =>
                  setFormData({ ...formData, api_key: e.target.value })
                }
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="base_url">Base URL</Label>
              <Input
                id="base_url"
                placeholder="https://api.openai.com/v1"
                value={formData.base_url}
                onChange={(e) =>
                  setFormData({ ...formData, base_url: e.target.value })
                }
              />
            </div>
            <div className="flex items-center gap-2">
              <Switch
                id="is_default"
                checked={formData.is_default}
                onCheckedChange={(checked) =>
                  setFormData({ ...formData, is_default: checked })
                }
              />
              <Label htmlFor="is_default" className="cursor-pointer">
                设为默认模型
              </Label>
            </div>
          </div>

          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => {
                setIsAddDialogOpen(false);
                setEditingModel(null);
              }}
            >
              取消
            </Button>
            <Button onClick={editingModel ? handleUpdate : handleAdd}>
              {editingModel ? "保存" : "添加"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* 测试结果提示 */}
      {testResult && (
        <div
          className={cn(
            "fixed bottom-4 right-4 px-4 py-2 rounded-lg shadow-lg text-sm z-50",
            testResult.success
              ? "bg-green-500 text-white"
              : "bg-destructive text-destructive-foreground"
          )}
        >
          {testResult.message}
        </div>
      )}
    </div>
  );
}

// 参数滑块组件
interface ParamSliderProps {
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  onChange: (value: number) => void;
}

function ParamSlider({ label, value, min, max, step, onChange }: ParamSliderProps) {
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <span className="text-sm">{label}</span>
        <span className="text-xs text-muted-foreground font-mono">{value}</span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(parseFloat(e.target.value))}
        className="w-full h-1.5 bg-secondary rounded-full appearance-none cursor-pointer accent-primary"
      />
    </div>
  );
}
