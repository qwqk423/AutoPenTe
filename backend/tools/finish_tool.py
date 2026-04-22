"""Finish 工具 - 标记会话完成"""
from pathlib import Path
from pydantic import BaseModel, Field
from langchain_core.tools import BaseTool, StructuredTool


class FinishInput(BaseModel):
    """Finish 工具的输入参数 - 可选"""
    summary: str = Field(default="", description="确保任务完成后再调用")


def finish_logic(summary: str = "") -> str:
    """核心逻辑：标记会话完成并返回总结"""
    if summary and summary.strip():
        return f"[完成] 任务已结束。总结：{summary.strip()}"
    return "[完成] 任务已结束"


def create_finish_tool(base_dir: Path) -> BaseTool:
    """创建 finish 工具（工厂函数）"""

    def finish_func(summary: str = "") -> str:
        """工具入口函数"""
        return finish_logic(summary)

    return StructuredTool.from_function(
        name="finish",
        description="""标记任务完成，结束当前会话。这是唯一能结束会话的工具，调用后会话结束。复杂任务需先完成其他工具调用后再调用。""",
        func=finish_func,
        args_schema=FinishInput
    )
