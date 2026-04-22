"""Grep 精确搜索工具 - 基于 ripgrep 的模式匹配，适合已知具体代码片段"""
import platform
import re
import subprocess
from pathlib import Path
from typing import Dict, Any, Union, Optional, List
from pydantic import BaseModel, Field
from langchain_core.tools import BaseTool, StructuredTool

from utils.security import is_safe_path


def _ripgrep_available() -> bool:
    """检测 ripgrep (rg) 是否可用"""
    try:
        subprocess.run(["rg", "--version"], capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def _execute_python_grep(
    pattern: str,
    search_path: Path,
    glob: Optional[str] = None,
    case_sensitive: bool = True,
    show_line_numbers: bool = True,
    after_context: Optional[int] = None,
    before_context: Optional[int] = None,
    context: Optional[int] = None,
    output_mode: str = "content"
) -> str:
    """使用 Python 实现 grep 功能作为 ripgrep 的回退方案"""
    import fnmatch
    
    flags = 0 if case_sensitive else re.IGNORECASE
    regex = re.compile(pattern, flags)
    
    results = []
    file_matches = set()
    match_counts = {}
    
    # 确定上下文行数
    ctx_before = before_context if before_context else (context if context else 0)
    ctx_after = after_context if after_context else (context if context else 0)
    
    def should_include_file(file_path: Path) -> bool:
        if not glob:
            return True
        return fnmatch.fnmatch(file_path.name, glob) or fnmatch.fnmatch(str(file_path), glob)
    
    def read_file_lines(file_path: Path) -> List[str]:
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.readlines()
        except Exception:
            return []
    
    # 遍历目录
    if search_path.is_file():
        files_to_search = [search_path]
    else:
        files_to_search = [p for p in search_path.rglob('*') if p.is_file()]
    
    for file_path in files_to_search:
        if not should_include_file(file_path):
            continue
            
        lines = read_file_lines(file_path)
        if not lines:
            continue
            
        match_count = 0
        matched_lines = []
        
        for i, line in enumerate(lines):
            line_num = i + 1
            if regex.search(line):
                match_count += 1
                if output_mode == "files_with_matches":
                    file_matches.add(str(file_path))
                    break
                elif output_mode == "count":
                    continue
                else:
                    # content mode - 添加上下文
                    start = max(0, i - ctx_before)
                    end = min(len(lines), i + ctx_after + 1)
                    
                    for j in range(start, end):
                        ctx_line_num = j + 1
                        prefix = f"{ctx_line_num}:" if show_line_numbers else ""
                        line_content = lines[j].rstrip('\n\r')
                        
                        if j == i:
                            # 匹配行
                            matched_lines.append(f"{file_path}:{prefix}{line_content}")
                        else:
                            # 上下文行
                            matched_lines.append(f"{file_path}:{prefix}{line_content}")
        
        if output_mode == "count" and match_count > 0:
            match_counts[str(file_path)] = match_count
        elif output_mode == "content" and matched_lines:
            results.extend(matched_lines)
    
    # 格式化输出
    if output_mode == "files_with_matches":
        return "\n".join(sorted(file_matches)) if file_matches else ""
    elif output_mode == "count":
        return "\n".join(f"{fp}:{cnt}" for fp, cnt in sorted(match_counts.items()))
    else:
        return "\n".join(results)


class GrepInput(BaseModel):
    """Grep 工具的输入参数"""
    pattern: str = Field(description="正则表达式模式。搜索 arsenal/ 技能时，同时搜索: 容器名(tomcat/nginx/apache/jboss/weblogic)、框架名(struts2/spring/django/flask/thinkphp/codeigniter)、组件名(activemq/elasticsearch/geoserver/jenkins)、语言(java/php/python)、端口(8080/8443/9000/5000)、通用漏洞类型(sql_injection/file_upload/command_injection/ssrf/xxe/lfi_rfi)、反序列化(fastjson/shiro/ysoserial)。")
    path: Optional[str] = Field(default=None, description="搜索路径（相对工作目录）。搜索技能时通常用 'arsenal' 或 'arsenal/exploit'")
    glob: Optional[str] = Field(default=None, description="文件过滤，搜索技能时用 '**/SKILL.md'")
    output_mode: str = Field(default="content", description="输出模式: content(显示内容) / files_with_matches(仅显示文件) / count(计数)")
    case_sensitive: bool = Field(default=True, description="是否区分大小写，默认为true")
    show_line_numbers: bool = Field(default=True, description="在输出中显示行号，默认为true")
    after_context: Optional[int] = Field(default=None, description="显示每个匹配之后的行数（rg -A）")
    before_context: Optional[int] = Field(default=None, description="显示每个匹配之前的行数（rg -B）")
    context: Optional[int] = Field(default=None, description="显示每个匹配之前和之后的行数（rg -C）")
    head_limit: Optional[int] = Field(default=None, description="限制输出结果数量")
    multiline: bool = Field(default=False, description="启用多行模式（rg -U）")


def build_ripgrep_args(
    pattern: str,
    search_path: Path,
    glob: Optional[str] = None,
    case_sensitive: bool = True,
    show_line_numbers: bool = True,
    after_context: Optional[int] = None,
    before_context: Optional[int] = None,
    context: Optional[int] = None,
    multiline: bool = False
) -> List[str]:
    """构建 ripgrep 命令参数"""
    args = ["rg", pattern]
    
    # 输出模式
    args.extend(["--color", "never"])
    
    # 大小写敏感
    if not case_sensitive:
        args.append("-i")
    
    # 显示行号
    if show_line_numbers:
        args.append("-n")
    
    # 上下文行
    if context is not None:
        args.extend(["-C", str(context)])
    else:
        if after_context is not None:
            args.extend(["-A", str(after_context)])
        if before_context is not None:
            args.extend(["-B", str(before_context)])
    
    # 多行模式
    if multiline:
        args.append("-U")
    
    # glob 过滤
    if glob:
        args.extend(["--glob", glob])
    
    # 搜索路径
    args.append(str(search_path))
    
    return args


def _execute_rg(
    pattern: str,
    search_path: Path,
    glob: Optional[str] = None,
    case_sensitive: bool = True,
    show_line_numbers: bool = True,
    after_context: Optional[int] = None,
    before_context: Optional[int] = None,
    context: Optional[int] = None,
    multiline: bool = False,
    output_mode: str = "content"
) -> tuple[int, str, str]:
    """执行 ripgrep 命令，返回 (returncode, stdout, stderr)"""
    # 平台适配
    is_windows = platform.system() == "Windows"
    
    if output_mode == "files_with_matches":
        cmd = ["rg", "-l", "--color", "never"]
        if not case_sensitive:
            cmd.append("-i")
        if glob:
            cmd.extend(["--glob", glob])
        cmd.extend([pattern, str(search_path)])
    elif output_mode == "count":
        cmd = ["rg", "-c", "--color", "never"]
        if not case_sensitive:
            cmd.append("-i")
        if glob:
            cmd.extend(["--glob", glob])
        cmd.extend([pattern, str(search_path)])
    else:
        cmd = build_ripgrep_args(
            pattern=pattern,
            search_path=search_path,
            glob=glob,
            case_sensitive=case_sensitive,
            show_line_numbers=show_line_numbers,
            after_context=after_context,
            before_context=before_context,
            context=context,
            multiline=multiline
        )
    
    # Windows 平台适配: 使用 shell=False 并确保参数正确处理
    if is_windows:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            shell=False
        )
    else:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore"
        )
    
    return result.returncode, result.stdout, result.stderr


def grep_search(
    root_dir: Path,
    pattern: str,
    path: Optional[str] = None,
    glob: Optional[str] = None,
    output_mode: str = "content",
    case_sensitive: bool = True,
    show_line_numbers: bool = True,
    after_context: Optional[int] = None,
    before_context: Optional[int] = None,
    context: Optional[int] = None,
    head_limit: Optional[int] = None,
    multiline: bool = False
) -> str:
    """执行 grep 搜索"""
    # 安全检查
    safe, msg = is_safe_path(root_dir, path, allow_none=True)
    if not safe:
        return f"[安全拦截] {msg}"
    
    # 确定搜索路径
    if path:
        search_path = (root_dir / path).resolve()
    else:
        search_path = root_dir
    
    # 检查路径是否存在
    if not search_path.exists():
        return f"[错误] 路径不存在: {path or '.'}"
    
    try:
        # 检测 ripgrep 是否可用
        use_rg = _ripgrep_available()
        
        if use_rg:
            # 使用 ripgrep
            returncode, stdout, stderr = _execute_rg(
                pattern=pattern,
                search_path=search_path,
                glob=glob,
                case_sensitive=case_sensitive,
                show_line_numbers=show_line_numbers,
                after_context=after_context,
                before_context=before_context,
                context=context,
                multiline=multiline,
                output_mode=output_mode
            )
            
            # 处理结果
            if returncode == 0:
                output = stdout
            elif returncode == 1:
                # 没有找到匹配
                return f"[结果] 未找到匹配 '{pattern}' 的内容"
            else:
                return f"[错误] 搜索失败: {stderr}"
        else:
            # 使用 Python 回退方案
            output = _execute_python_grep(
                pattern=pattern,
                search_path=search_path,
                glob=glob,
                case_sensitive=case_sensitive,
                show_line_numbers=show_line_numbers,
                after_context=after_context,
                before_context=before_context,
                context=context,
                output_mode=output_mode
            )
        
        # 限制输出数量
        if head_limit and output:
            lines = output.split("\n")
            if len(lines) > head_limit:
                output = "\n".join(lines[:head_limit]) + f"\n\n...[已截断，仅显示前 {head_limit} 行]"
        
        if not output or not output.strip():
            return f"[结果] 未找到匹配 '{pattern}' 的内容"
        
        return output
        
    except FileNotFoundError:
        is_windows = platform.system() == "Windows"
        if is_windows:
            return (
                "[提示] 未找到 ripgrep (rg) 命令，已使用 Python 回退方案进行搜索。\n"
                "如需安装 ripgrep 以获得更好性能，Windows 用户可通过以下方式安装:\n"
                "  - Chocolatey: choco install ripgrep\n"
                "  - Scoop: scoop install ripgrep\n"
                "  - GitHub: https://github.com/BurntSushi/ripgrep/releases"
            )
        else:
            return (
                "[提示] 未找到 ripgrep (rg) 命令，已使用 Python 回退方案进行搜索。\n"
                "如需安装 ripgrep 以获得更好性能:\n"
                "  - Ubuntu/Debian: sudo apt-get install ripgrep\n"
                "  - macOS: brew install ripgrep\n"
                "  - 其他: https://github.com/BurntSushi/ripgrep"
            )
    except Exception as e:
        return f"[错误] 搜索失败: {str(e)}"


def create_grep_tool(base_dir: Path) -> BaseTool:
    """创建 Grep 精确搜索工具"""
    root_dir = (base_dir / "workspace").resolve()
    
    def grep_func(
        pattern: str,
        path: Optional[str] = None,
        glob: Optional[str] = None,
        output_mode: str = "content",
        case_sensitive: bool = True,
        show_line_numbers: bool = True,
        after_context: Optional[int] = None,
        before_context: Optional[int] = None,
        context: Optional[int] = None,
        head_limit: Optional[int] = None,
        multiline: bool = False
    ) -> str:
        """Grep 搜索入口函数"""
        if not pattern:
            return "[错误] pattern 不能为空"
        
        return grep_search(
            root_dir=root_dir,
            pattern=pattern,
            path=path,
            glob=glob,
            output_mode=output_mode,
            case_sensitive=case_sensitive,
            show_line_numbers=show_line_numbers,
            after_context=after_context,
            before_context=before_context,
            context=context,
            head_limit=head_limit,
            multiline=multiline
        )
    
    return StructuredTool.from_function(
        name="grep",
        description=f"""搜索工具 - 在 arsenal/ 中查找技能文件或搜索代码。工作目录: {base_dir / "workspace/"}。应从workspace/之后开始搜索，不能包含workspace。""",
        func=grep_func,
        args_schema=GrepInput
    )
