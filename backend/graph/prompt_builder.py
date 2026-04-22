"""System Prompt 组装器"""
import platform
import sys
from pathlib import Path
from typing import List, Optional, Dict, Any
import tiktoken

from utils.logger import get_logger

logger = get_logger("PromptBuilder")

# Token 限制
MAX_FILE_CHARS = 20000  # 单文件字符限制

# 延迟初始化 encoding，避免模块导入时失败
def _get_encoding():
    """获取 tiktoken encoding（延迟初始化）"""
    try:
        return tiktoken.get_encoding("cl100k_base")
    except Exception as e:
        logger.error(f"加载 tiktoken encoding 失败: {e}")
        return None


# 全局 encoding 实例（延迟初始化）
_ENCODING = None


def _ensure_encoding():
    """确保 encoding 已初始化"""
    global _ENCODING
    if _ENCODING is None:
        _ENCODING = _get_encoding()
    return _ENCODING


def count_tokens(text: str) -> int:
    """计算 token 数"""
    encoding = _ensure_encoding()
    if encoding is None:
        # Fallback: 使用字符数估算（约4字符/token）
        logger.warning("tiktoken encoding 不可用，使用字符数估算 token")
        return len(text) // 4
    
    try:
        return len(encoding.encode(text))
    except Exception as e:
        logger.warning(f"token 计算失败: {e}，使用字符数估算")
        return len(text) // 4


def truncate_text(text: str, max_chars: int = MAX_FILE_CHARS) -> str:
    """截断文本"""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n\n...[truncated]"


def read_file_safe(path: Path) -> str:
    """安全读取文件"""
    if not path.exists():
        logger.debug(f"文件不存在: {path}")
        return ""
    try:
        content = path.read_text(encoding="utf-8")
        truncated = truncate_text(content)
        if len(truncated) < len(content):
            logger.debug(f"文件内容截断: {path} ({len(content)} -> {len(truncated)} 字符)")
        return truncated
    except UnicodeDecodeError as e:
        logger.warning(f"文件编码错误 [{path}]: {e}")
        return f"[读取失败: 编码错误 {e}]"
    except PermissionError as e:
        logger.warning(f"读取文件权限不足 [{path}]: {e}")
        return f"[读取失败: 权限不足 {e}]"
    except Exception as e:
        logger.error(f"读取文件失败 [{path}]: {e}")
        return f"[读取失败: {e}]"


def get_platform_info() -> Dict[str, str]:
    """获取运行平台信息（仅包含对代码执行有影响的信息）
    
    Returns:
        包含平台关键信息的字典
    """
    info = {
        "system": platform.system(),  # Windows, Linux, Darwin
        "platform": sys.platform,     # win32, linux, darwin
        "machine": platform.machine(), # AMD64, x86_64, arm64
    }
    
    # 检测是否为 WSL（影响文件系统路径和命令选择）
    if "microsoft" in platform.release().lower() or "wsl" in platform.release().lower():
        info["wsl"] = "true"
    
    return info


def format_platform_section(info: Dict[str, str]) -> str:
    """格式化平台信息为 system prompt 部分（仅包含影响代码执行的关键信息）
    
    Args:
        info: 平台信息字典
        
    Returns:
        格式化的平台信息字符串
    """
    lines = ["", "<!-- Platform Information -->", "<platform_info>"]
    
    # 核心平台标识（影响命令语法和工具选择）
    system = info.get("system", "Unknown")
    platform_type = info.get("platform", "unknown")
    machine = info.get("machine", "")
    
    lines.append(f"  <os>{system}</os>")
    lines.append(f"  <platform>{platform_type}</platform>")
    lines.append(f"  <architecture>{machine}</architecture>")
    
    # WSL 标记（影响文件系统路径）
    if info.get("wsl") == "true":
        lines.append("  <wsl>true</wsl>")
    
    lines.append("</platform_info>")
    
    # 添加平台特定的执行指令
    lines.append("")
    lines.append("<!-- Platform-specific Instructions -->")
    lines.append("<platform_instructions>")
    
    if system == "Windows":
        lines.append("  - 使用 PowerShell 或 cmd 语法执行命令")
        lines.append("  - 路径分隔符使用反斜杠 (\\)")
        lines.append("  - 可用工具: cmd, powershell, wsl (如果已安装)")
    elif system == "Linux":
        lines.append("  - 使用 bash/sh 语法执行命令")
        lines.append("  - 路径分隔符使用正斜杠 (/)")
        lines.append("  - 可用工具: bash, sh, python3")
        if info.get("wsl") == "true":
            lines.append("  - 当前在 WSL 环境中，可同时访问 Windows 和 Linux 文件系统")
    elif system == "Darwin":
        lines.append("  - 使用 zsh/bash 语法执行命令")
        lines.append("  - 路径分隔符使用正斜杠 (/)")
        lines.append("  - macOS 特定工具: osascript, brew (如果已安装)")
        if machine == "arm64":
            lines.append("  - Apple Silicon 芯片: 注意 Rosetta 2 兼容性")
    else:
        lines.append("  - 使用标准 shell 语法执行命令")
    
    lines.append("</platform_instructions>")
    
    return "\n".join(lines)


class PromptBuilder:
    """System Prompt 构建器"""

    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.workspace_dir = base_dir / "workspace"
        self._skills_cache = None
        self._platform_info = None
        logger.debug(f"PromptBuilder初始化: base_dir={base_dir}")

    def _load_skills(self) -> List[Dict[str, Any]]:
        """加载所有技能"""
        if self._skills_cache is not None:
            return self._skills_cache

        from tools.skills_scanner import scan_skills, scan_arsenal

        skills = []
        skills_dir = self.workspace_dir / "skills"
        arsenal_dir = self.workspace_dir / "arsenal"

        skills.extend(scan_skills(skills_dir))
        skills.extend(scan_arsenal(arsenal_dir))

        self._skills_cache = skills
        return skills

    def _build_skills_section(self) -> str:
        """构建技能列表部分"""
        skills = self._load_skills()

        if not skills:
            return ""

        lines = ["", "<!-- Available Skills -->", "<available_skills>"]

        for skill in skills:
            lines.append("  <skill>")
            lines.append(f"    <name>{skill['name']}</name>")
            lines.append(f"    <description>{skill['description']}</description>")
            lines.append(f"    <location>{skill['location']}</location>")
            lines.append("  </skill>")

        lines.append("</available_skills>")
        return "\n".join(lines)

    def _get_platform_section(self) -> str:
        """获取平台信息部分（带缓存）"""
        if self._platform_info is None:
            self._platform_info = get_platform_info()
            logger.debug(f"平台信息已获取: {self._platform_info['system']} ({self._platform_info['platform']})")
        return format_platform_section(self._platform_info)

    def build_system_prompt(self, rag_mode: bool = False, thinking_enabled: bool = True) -> str:
        """构建完整的 System Prompt

        Args:
            rag_mode: 是否启用 RAG 模式（当前未使用，预留参数）
            thinking_enabled: 是否启用思考模式（当前未使用，预留参数）

        TODO: 实现 rag_mode 和 thinking_enabled 参数的功能
        """
        parts = []

        # 1. 添加平台信息（动态识别，非写死）
        platform_section = self._get_platform_section()
        parts.append(platform_section)

        agents = self.workspace_dir / "SOUL.md"
        content = read_file_safe(agents)
        if content:
            parts.append(f"<!-- Agents Guide -->\n{content}")
            logger.debug(f"SOUL.md已加载: {len(content)} 字符")
        else:
            logger.warning(f"SOUL.md为空或不存在: {agents}")

        skills_section = self._build_skills_section()
        if skills_section:
            parts.append(skills_section)

        result = "\n\n".join(parts)
        logger.debug(f"System Prompt构建完成: {len(result)} 字符")
        return result
    
    def get_file_tokens(self, relative_path: str) -> Dict[str, Any]:
        """获取文件的 token 统计"""
        path = self.base_dir / relative_path
        if not path.exists():
            return {"path": relative_path, "exists": False, "chars": 0, "tokens": 0}
        
        try:
            content = path.read_text(encoding="utf-8")
            tokens = count_tokens(content)
            return {
                "path": relative_path,
                "exists": True,
                "chars": len(content),
                "tokens": tokens
            }
        except UnicodeDecodeError as e:
            logger.warning(f"统计文件token编码错误 [{relative_path}]: {e}")
            return {"path": relative_path, "exists": True, "error": f"编码错误: {e}", "chars": 0, "tokens": 0}
        except PermissionError as e:
            logger.warning(f"统计文件token权限不足 [{relative_path}]: {e}")
            return {"path": relative_path, "exists": True, "error": f"权限不足: {e}", "chars": 0, "tokens": 0}
        except Exception as e:
            logger.error(f"统计文件token失败 [{relative_path}]: {e}")
            return {"path": relative_path, "exists": True, "error": str(e), "chars": 0, "tokens": 0}
    
    def get_all_files_tokens(self) -> Dict[str, Any]:
        """获取所有 System Prompt 组件的 token 统计"""
        files = [
            "workspace/SOUL.md"
        ]
        
        results = []
        total_tokens = 0
        
        for f in files:
            info = self.get_file_tokens(f)
            results.append(info)
            if info.get("exists") and "tokens" in info:
                total_tokens += info["tokens"]
        
        logger.debug(f"System Prompt组件Token统计: {total_tokens} tokens")
        
        return {
            "files": results,
            "total_tokens": total_tokens
        }
