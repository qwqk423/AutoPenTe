"""工具注册工厂"""
from pathlib import Path
from typing import List
from langchain_core.tools import BaseTool

from .terminal_tool import create_terminal_tool
from .python_repl_tool import create_python_repl_tool
from .read_file_tool import create_read_file_tool
from .todo_tool import create_todo_tool
from .grep_tool import create_grep_tool
from .finish_tool import create_finish_tool


def get_all_tools(base_dir: Path) -> List[BaseTool]:
    """获取渗透测试核心工具"""
    return [
        create_terminal_tool(base_dir),
        create_python_repl_tool(),
        create_read_file_tool(base_dir),
        create_todo_tool(base_dir),
        create_grep_tool(base_dir),
        create_finish_tool(base_dir),
    ]
