"""Mission 上下文传递机制 - 使用 contextvars 实现线程/协程安全的上下文存储"""
import contextvars
from typing import Optional

from docker_sandbox import MissionSandbox

current_sandbox: contextvars.ContextVar[Optional["MissionSandbox"]] = contextvars.ContextVar(
    "current_sandbox", default=None
)

current_mission_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "current_mission_id", default=None
)


def get_current_sandbox() -> Optional["MissionSandbox"]:
    """获取当前上下文的 Sandbox 实例"""
    return current_sandbox.get()


def set_current_sandbox(sandbox: "MissionSandbox") -> contextvars.Token:
    """设置当前上下文的 Sandbox 实例，返回 Token 用于 reset"""
    current_mission_id.set(sandbox.mission_id)
    return current_sandbox.set(sandbox)


def reset_current_sandbox(token: contextvars.Token):
    """重置当前上下文的 Sandbox 实例"""
    current_sandbox.reset(token)
    current_mission_id.set(None)


def get_current_mission_id() -> Optional[str]:
    """获取当前 Mission ID"""
    return current_mission_id.get()
