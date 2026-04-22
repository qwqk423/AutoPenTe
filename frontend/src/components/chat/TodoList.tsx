"use client";

import { useState } from "react";
import { Check, Circle, Trash2, Plus } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export interface TodoItem {
  id: string;
  text: string;
  completed: boolean;
}

interface TodoListProps {
  items?: TodoItem[];
  onAdd?: (text: string) => void;
  onToggle?: (id: string) => void;
  onDelete?: (id: string) => void;
  className?: string;
}

export function TodoList({
  items = [],
  onAdd,
  onToggle,
  onDelete,
  className,
}: TodoListProps) {
  const [newTodo, setNewTodo] = useState("");

  const handleAdd = () => {
    if (newTodo.trim() && onAdd) {
      onAdd(newTodo.trim());
      setNewTodo("");
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter") {
      handleAdd();
    }
  };

  // 示例数据
  const defaultItems: TodoItem[] = [
    { id: "1", text: "扫描目标端口", completed: true },
    { id: "2", text: "识别服务版本", completed: true },
    { id: "3", text: "查找已知漏洞", completed: false },
    { id: "4", text: "执行漏洞利用", completed: false },
  ];

  const displayItems = items.length > 0 ? items : defaultItems;

  return (
    <div className={cn("space-y-2", className)}>
      {/* 添加新任务 */}
      {onAdd && (
        <div className="flex gap-2">
          <Input
            value={newTodo}
            onChange={(e) => setNewTodo(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="添加新任务..."
            className="flex-1"
          />
          <Button size="icon" onClick={handleAdd} disabled={!newTodo.trim()}>
            <Plus className="h-4 w-4" />
          </Button>
        </div>
      )}

      {/* 任务列表 */}
      <div className="space-y-1">
        {displayItems.map((item) => (
          <div
            key={item.id}
            className={cn(
              "flex items-center gap-2 p-2 rounded-md transition-colors",
              "hover:bg-muted/50",
              item.completed && "opacity-60"
            )}
          >
            <button
              onClick={() => onToggle?.(item.id)}
              className="flex-shrink-0"
            >
              {item.completed ? (
                <Check className="h-4 w-4 text-green-500" />
              ) : (
                <Circle className="h-4 w-4 text-muted-foreground" />
              )}
            </button>
            <span
              className={cn(
                "flex-1 text-sm",
                item.completed && "line-through text-muted-foreground"
              )}
            >
              {item.text}
            </span>
            {onDelete && (
              <button
                onClick={() => onDelete(item.id)}
                className="opacity-0 group-hover:opacity-100 hover:text-red-500 transition-opacity"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            )}
          </div>
        ))}
      </div>

      {/* 统计 */}
      <div className="text-xs text-muted-foreground pt-2 border-t">
        {displayItems.filter((i) => i.completed).length} / {displayItems.length} 完成
      </div>
    </div>
  );
}

export default TodoList;
