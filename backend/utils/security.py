"""安全工具函数 - 提供路径安全检查等安全相关功能"""
import os
from pathlib import Path
from typing import Optional, Tuple


def is_safe_path(
    root_dir: Path,
    target_path: Optional[str],
    allow_none: bool = False
) -> Tuple[bool, Optional[str]]:
    """安全检查：确保目标路径在指定的根目录内，防止目录遍历攻击
    
    Args:
        root_dir: 允许的根目录
        target_path: 要检查的目标路径（相对于root_dir）
        allow_none: 是否允许target_path为None，为True时返回(True, None)
        
    Returns:
        tuple[bool, Optional[str]]: (是否安全, 错误信息)
        - 安全时返回 (True, None)
        - 不安全时返回 (False, 错误描述)
    """
    # 处理 None 情况
    if target_path is None:
        if allow_none:
            return True, None
        return False, "目标路径不能为 None"
    
    # 检查路径遍历攻击特征
    if ".." in target_path:
        return False, "路径包含非法字符 '..'"
    
    if "~" in target_path:
        return False, "路径包含非法字符 '~'"
    
    # 解析并验证路径
    try:
        # 处理绝对路径
        if Path(target_path).is_absolute():
            target = Path(target_path).resolve()
        else:
            target = (root_dir / target_path).resolve()
        
        # 检查是否在 root_dir 内
        target.relative_to(root_dir)
        
    except ValueError:
        return False, "路径逃逸检测: 禁止访问项目目录外的文件"
    except Exception as e:
        return False, f"无效的路径: {str(e)}"
    
    return True, None


def is_path_allowed(
    file_path: str,
    allowed_prefixes: Optional[list] = None,
    allowed_root_files: Optional[list] = None
) -> Tuple[bool, str]:
    """检查路径是否允许访问（基于前缀的白名单检查）
    
    Args:
        file_path: 要检查的文件路径
        allowed_prefixes: 允许的目录前缀列表（默认使用workspace/和knowledge/）
        allowed_root_files: 允许的根目录文件列表
        
    Returns:
        tuple[bool, str]: (是否允许, 错误信息/空字符串)
    """
    # 默认允许的前缀
    if allowed_prefixes is None:
        allowed_prefixes = ["workspace/", "knowledge/"]
    if allowed_root_files is None:
        allowed_root_files = []
    
    # 检查路径遍历
    if ".." in file_path:
        return False, "路径包含非法字符 '..'"
    
    if "~" in file_path:
        return False, "路径包含非法字符 '~'"
    
    if file_path.startswith("/"):
        return False, "路径不能以 '/' 开头"
    
    # 检查是否在允许的目录下
    for prefix in allowed_prefixes:
        if file_path.startswith(prefix):
            return True, ""
    
    # 检查是否是允许的根目录文件
    if file_path in allowed_root_files:
        return True, ""
    
    return False, f"路径不在允许范围内: {file_path}"
