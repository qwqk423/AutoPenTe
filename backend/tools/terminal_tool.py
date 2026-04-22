"""命令行操作工具 - 沙箱终端"""
import platform
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Optional, Union, Dict, Any
from pydantic import BaseModel, Field
from langchain_core.tools import BaseTool, StructuredTool

backend_dir = Path(__file__).parent.parent
if str(backend_dir) not in sys.path:
    sys.path.append(str(backend_dir))

from utils.logger import get_logger

logger = get_logger("TerminalTool")

# 导入证据收集工具
try:
    from tools.evidence_tool import save_evidence
    EVIDENCE_ENABLED = True
except ImportError:
    EVIDENCE_ENABLED = False
    logger.warning("证据收集工具未加载，终端命令将不会被记录")

BLACKLISTED_COMMANDS = [
    r"rm\s+-rf\s+/",
    r"rm\s+-rf\s+/\s*",
    r"mkfs",
    r"dd\s+if=.*of=/dev/",
    r"shutdown",
    r"reboot",
    r"halt",
    r":\(\)\s*\{\s*:\|\:&\s*\};\s*:",
    r">\s*/dev/",
    r"curl\s+.*\s*\|\s*sh",
    r"wget\s+.*\s*\|\s*sh",
    # Windows 高危命令
    r"rd\s+/s\s+/q\s+[a-zA-Z]:\\",       # Windows 强制删除目录
    r"del\s+/f\s+/s\s+/q\s+[a-zA-Z]:\\",  # Windows 强制删除文件
    r"format\s+[a-zA-Z]:",                # Windows 格式化磁盘
    r"diskpart.*clean",                    # Windows 磁盘清理
]


def is_command_safe(command: str) -> tuple[bool, Optional[str]]:
    """检查命令是否安全"""
    for pattern in BLACKLISTED_COMMANDS:
        if re.search(pattern, command, re.IGNORECASE):
            logger.warning(f"高危命令被拦截: {command[:100]}..., 匹配模式: {pattern}")
            return False, f"命令包含高危操作，已被拦截: {pattern}"
    return True, None


def execute_command_local(commands: Union[str, list], root_dir: Optional[Path] = None, mission_id: Optional[str] = None) -> str:
    """在本地执行命令（subprocess fallback）
    
    Args:
        commands: 要执行的命令
        root_dir: 工作目录
        mission_id: 可选的 Mission ID，用于证据收集
    """
    if isinstance(commands, list):
        commands = " ".join(str(c) for c in commands)
    elif not isinstance(commands, str):
        commands = str(commands)

    commands = commands.strip()
    if not commands:
        logger.warning("命令为空")
        return "[错误] 命令不能为空"

    safe, msg = is_command_safe(commands)
    if not safe:
        # 记录被拦截的命令
        if EVIDENCE_ENABLED and mission_id:
            save_evidence(
                mission_id=mission_id,
                step_name="command_blocked",
                content=f"命令被安全拦截: {commands}\n原因: {msg}",
                evidence_type="command_output",
                command=commands,
                exit_code=-1,
                metadata={"blocked": True, "reason": msg}
            )
        return f"[安全拦截] {msg}"

    logger.debug(f"执行本地命令: {commands[:100]}{'...' if len(commands) > 100 else ''}, cwd={root_dir}")

    start_time = __import__('time').time()
    try:
        # 跨平台兼容：Windows 使用 shell=False + shlex.split
        if platform.system() == "Windows":
            result = subprocess.run(
                shlex.split(commands, posix=False),
                shell=False,
                capture_output=True,
                timeout=30,
                cwd=str(root_dir) if root_dir else None
            )
        else:
            result = subprocess.run(
                commands,
                shell=True,
                capture_output=True,
                timeout=30,
                cwd=str(root_dir) if root_dir else None
            )
        duration = __import__('time').time() - start_time

        logger.debug(f"命令执行完成: returncode={result.returncode}")

        def decode_output(data: bytes) -> str:
            if not data:
                return ""
            encodings = ['utf-8', 'gbk', 'gb2312', 'gb18030', 'latin-1', 'cp1252']
            for enc in encodings:
                try:
                    return data.decode(enc, errors='strict')
                except UnicodeDecodeError:
                    continue
            return data.decode('utf-8', errors='replace')

        stdout = decode_output(result.stdout)
        stderr = decode_output(result.stderr)

        output = stdout
        if stderr:
            output += "\n[stderr] " + stderr
            logger.debug(f"命令 stderr: {stderr[:200]}{'...' if len(stderr) > 200 else ''}")

        if len(output) > 5000:
            logger.debug(f"输出截断: {len(output)} -> 5000 字符")
            output = output[:5000] + "\n...[输出已截断]"

        if result.returncode != 0:
            logger.warning(f"命令返回非零状态码: {result.returncode}")

        # 保存证据
        if EVIDENCE_ENABLED and mission_id:
            # 判断证据类型
            ev_type = "nmap_scan" if "nmap" in commands.lower() else "command_output"
            save_evidence(
                mission_id=mission_id,
                step_name=f"terminal_{ev_type}",
                content=output,
                evidence_type=ev_type,
                command=commands,
                exit_code=result.returncode,
                duration=duration,
                metadata={"execution_mode": "local", "cwd": str(root_dir) if root_dir else None}
            )

        logger.info(f"命令执行成功: {commands[:50]}{'...' if len(commands) > 50 else ''}")
        return output if output else "[命令执行完成，无输出]"

    except subprocess.TimeoutExpired:
        duration = __import__('time').time() - start_time
        error_msg = "[错误] 命令执行超时 (30s)"
        logger.error(f"命令执行超时 (30s): {commands[:100]}")
        
        # 记录超时证据
        if EVIDENCE_ENABLED and mission_id:
            save_evidence(
                mission_id=mission_id,
                step_name="command_timeout",
                content=error_msg,
                evidence_type="command_output",
                command=commands,
                exit_code=-1,
                duration=duration,
                metadata={"timeout": True}
            )
        return error_msg
    except subprocess.SubprocessError as e:
        error_msg = f"[错误] 子进程错误: {str(e)}"
        logger.error(f"子进程错误: {type(e).__name__}: {e}")
        return error_msg
    except Exception as e:
        error_msg = f"[错误] {str(e)}"
        logger.error(f"命令执行失败: {type(e).__name__}: {e}")
        return error_msg


def execute_command_sandbox(command: str, mission_id: Optional[str] = None) -> str:
    """在 Docker 沙箱中执行命令
    
    Args:
        command: 要执行的命令
        mission_id: 可选的 Mission ID，用于证据收集
    """
    from graph.mission_context import get_current_sandbox, get_current_mission_id as ctx_get_mission_id

    # 如果没有提供 mission_id，尝试从上下文获取
    if mission_id is None:
        mission_id = ctx_get_mission_id()

    safe, msg = is_command_safe(command)
    if not safe:
        # 记录被拦截的命令
        if EVIDENCE_ENABLED and mission_id:
            save_evidence(
                mission_id=mission_id,
                step_name="sandbox_command_blocked",
                content=f"沙箱命令被安全拦截: {command}\n原因: {msg}",
                evidence_type="command_output",
                command=command,
                exit_code=-1,
                metadata={"blocked": True, "reason": msg, "execution_mode": "sandbox"}
            )
        return f"[安全拦截] {msg}"

    sandbox = get_current_sandbox()
    if not sandbox:
        return "[错误] No active sandbox in current context"

    parse_format = "nmap" if "nmap" in command else "raw"

    logger.debug(f"沙箱执行命令: {command[:100]}...")

    try:
        result = sandbox.exec(command, timeout=60, parse_format=parse_format)
        output = result.to_agent_view()
        
        # 保存证据
        if EVIDENCE_ENABLED and mission_id:
            # 判断证据类型
            if "nmap" in command.lower():
                ev_type = "nmap_scan"
                step_name = "nmap_scan"
            elif "id" in command.lower() and ("uid=0" in output or "root" in output.lower()):
                ev_type = "shell_session"
                step_name = "root_shell_confirm"
            else:
                ev_type = "shell_session"
                step_name = "terminal_command"
            
            save_evidence(
                mission_id=mission_id,
                step_name=step_name,
                content=output,
                evidence_type=ev_type,
                command=command,
                exit_code=result.exit_code,
                duration=result.duration,
                metadata={
                    "execution_mode": "sandbox",
                    "has_structured_data": result.structured is not None
                }
            )
        
        return output
    except Exception as e:
        error_msg = f"[错误] {str(e)}"
        logger.error(f"沙箱命令执行失败: {e}")
        
        # 记录错误证据
        if EVIDENCE_ENABLED and mission_id:
            save_evidence(
                mission_id=mission_id,
                step_name="sandbox_command_error",
                content=error_msg,
                evidence_type="command_output",
                command=command,
                exit_code=-1,
                metadata={"error": str(e), "execution_mode": "sandbox"}
            )
        
        return error_msg


class TerminalInput(BaseModel):
    """终端工具的输入参数"""
    commands: str = Field(description="要执行的命令字符串，如 'nmap -sV -p 80,8080 127.0.0.1', 'curl -s http://target:8080/'。支持 && 组合。不要传数组或对象。")


def create_terminal_tool(base_dir: Path, use_sandbox: bool = True) -> BaseTool:
    """创建终端工具"""
    workspace_dir = (base_dir / "workspace").resolve()
    logger.debug(f"终端工具工作目录: {workspace_dir}, use_sandbox={use_sandbox}")

    def terminal_func(commands: str) -> str:
        """执行 shell 命令"""
        from graph.mission_context import get_current_sandbox, get_current_mission_id

        if not commands or not commands.strip():
            logger.warning("命令为空")
            return "[错误] 命令不能为空"

        # 获取当前 Mission ID 用于证据收集
        mission_id = get_current_mission_id()

        if use_sandbox:
            sandbox = get_current_sandbox()
            if sandbox:
                return execute_command_sandbox(commands, mission_id=mission_id)

        return execute_command_local(commands, root_dir=workspace_dir, mission_id=mission_id)

    return StructuredTool.from_function(
        name="terminal",
        description=f"""执行 Shell 命令。工作目录: {base_dir / "workspace"}。30秒超时，输出最多5000字符，高危命令会被拦截。""",
        func=terminal_func,
        args_schema=TerminalInput
    )
