"""文件读取工具 - 直接读取已知路径的文件内容"""
import sys
from pathlib import Path
from typing import Optional, Union, Dict, Any
from pydantic import BaseModel, Field
from langchain_core.tools import BaseTool, StructuredTool

backend_dir = Path(__file__).parent.parent
if str(backend_dir) not in sys.path:
    sys.path.append(str(backend_dir))

from utils.logger import get_logger
from utils.security import is_safe_path

logger = get_logger("ReadFileTool")


def read_file_content(root_dir: Path, file_path: str, max_chars: int = 10000) -> str:
    """读取文件内容"""
    safe, msg = is_safe_path(root_dir, file_path)
    if not safe:
        return f"[安全拦截] {msg}"

    try:
        target = (root_dir / file_path).resolve()

        if not target.exists():
            logger.warning(f"文件不存在: {file_path}")
            return f"[错误] 文件不存在: {file_path}"

        if target.is_dir():
            logger.warning(f"路径是目录而非文件: {file_path}")
            return f"[错误] 路径是目录，不是文件: {file_path}"

        # 读取文件
        with open(target, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        # 记录原始大小
        total_chars = len(content)

        # 截断输出
        if len(content) > max_chars:
            content = content[:max_chars] + f"\n\n...[内容已截断，共 {total_chars} 字符]"
            logger.debug(f"文件内容截断: {file_path} ({total_chars} -> {max_chars} 字符)")

        logger.info(f"文件读取成功: {file_path}, 大小={total_chars} 字符")
        return content

    except PermissionError as e:
        logger.error(f"读取文件权限不足: {file_path}, {e}")
        return f"[错误] 读取失败: 权限不足 {e}"
    except UnicodeDecodeError as e:
        logger.error(f"文件编码错误: {file_path}, {e}")
        return f"[错误] 读取失败: 编码错误 {e}"
    except Exception as e:
        logger.error(f"读取文件失败: {file_path}, {type(e).__name__}: {e}")
        return f"[错误] 读取失败: {str(e)}"


class ReadFileInput(BaseModel):
    """文件读取工具的输入参数"""
    file_path: str = Field(description="相对 workspace 的文件路径。示例: 'SOUL.md', 'arsenal/exploit/component/tomcat_cve_2017_12615_put_rce/SKILL.md', 'arsenal/exploit/web_framework/thinkphp_5023_rce/SKILL.md'。先用 grep 搜索找到路径，再读取。")

def create_read_file_tool(base_dir: Path) -> BaseTool:
    """创建文件读取工具"""
    root_dir = (base_dir / "workspace").resolve()
    logger.debug(f"文件读取工具工作目录: {root_dir}")

    def read_func(file_path: str) -> str:
        """读取指定文件的内容"""
        if not file_path or not file_path.strip():
            logger.warning("文件路径为空")
            return "[错误] 文件路径不能为空"

        logger.debug(f"读取文件: {file_path}")
        return read_file_content(root_dir, file_path)

    return StructuredTool.from_function(
        name="read_file",
        description=f"""读取文件内容。工作目录: {base_dir / "workspace"}。路径相对于 workspace，不要加 'workspace/' 前缀。""",
        func=read_func,
        args_schema=ReadFileInput
    )
