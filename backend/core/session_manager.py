"""Session Manager - 会话管理器

封装会话的创建、读取、更新、删除 (CRUD) 操作
以及对话压缩功能
"""
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

from utils.logger import get_logger

logger = get_logger("SessionManager")


class SessionManager:
    """会话管理器 - 管理会话的持久化存储"""
    
    def __init__(self, base_dir: Path):
        """
        初始化会话管理器
        
        Args:
            base_dir: 项目基础目录
        """
        self.base_dir = base_dir
        self.sessions_dir = base_dir / "sessions"
        self.original_dir = self.sessions_dir / "original"
        self.efficient_dir = self.sessions_dir / "efficient"
        self._ensure_directories()
    
    def _ensure_directories(self):
        """确保会话目录存在"""
        self.original_dir.mkdir(parents=True, exist_ok=True)
        self.efficient_dir.mkdir(parents=True, exist_ok=True)
    
    def load_original_session(self, session_id: str) -> Dict[str, Any]:
        """
        加载原始会话数据
        
        Args:
            session_id: 会话ID
            
        Returns:
            会话数据字典
            
        Raises:
            FileNotFoundError: 会话不存在
        """
        original_file = self.original_dir / f"{session_id}.json"
        
        if not original_file.exists():
            raise FileNotFoundError(f"会话不存在: {session_id}")
        
        with open(original_file, "r", encoding="utf-8") as f:
            return json.load(f)
    
    def load_session_for_agent(self, session_id: str) -> List[Dict[str, Any]]:
        """
        加载会话历史记录供 Agent 使用
        
        优先使用 efficient 版本（压缩后的），如果不存在则使用 original
        
        Args:
            session_id: 会话ID
            
        Returns:
            消息历史记录列表
        """
        # 优先尝试 efficient 版本
        efficient_file = self.efficient_dir / f"{session_id}.json"
        if efficient_file.exists():
            with open(efficient_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("messages", [])
        
        # 回退到 original 版本
        original_file = self.original_dir / f"{session_id}.json"
        if original_file.exists():
            with open(original_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("messages", [])
        
        return []
    
    def save_message(
        self,
        session_id: str,
        role: str,
        content: str,
        images: Optional[List[str]] = None,
        tool_calls: Optional[List[Dict]] = None,
        tool_call_id: Optional[str] = None
    ):
        """
        保存消息到会话
        
        Args:
            session_id: 会话ID
            role: 消息角色 (user, assistant, tool)
            content: 消息内容
            images: 图片列表（可选）
            tool_calls: 工具调用列表（可选）
            tool_call_id: 工具调用ID（可选，用于tool角色）
        """
        original_file = self.original_dir / f"{session_id}.json"
        
        if not original_file.exists():
            raise FileNotFoundError(f"会话不存在: {session_id}")
        
        # 读取现有数据
        with open(original_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        # 构建消息
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        }
        
        if images:
            message["images"] = images
        
        if tool_calls:
            message["tool_calls"] = tool_calls
        
        if tool_call_id:
            message["tool_call_id"] = tool_call_id
        
        # 添加到消息列表
        if "messages" not in data:
            data["messages"] = []
        data["messages"].append(message)
        
        # 更新更新时间
        data["updated_at"] = datetime.now().isoformat()
        
        # 保存回文件
        with open(original_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.debug(f"消息已保存 [{session_id}]: role={role}")
    
    def update_title(self, session_id: str, title: str):
        """
        更新会话标题
        
        Args:
            session_id: 会话ID
            title: 新标题
        """
        original_file = self.original_dir / f"{session_id}.json"
        efficient_file = self.efficient_dir / f"{session_id}.json"
        
        # 更新 original 文件
        if original_file.exists():
            with open(original_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            data["title"] = title
            data["updated_at"] = datetime.now().isoformat()
            
            with open(original_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        
        # 同步更新 efficient 文件
        if efficient_file.exists():
            with open(efficient_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            data["title"] = title
            data["updated_at"] = datetime.now().isoformat()
            
            with open(efficient_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"会话标题已更新 [{session_id}]: {title}")
    
    def create_session(self, title: str = "新对话") -> str:
        """
        创建新会话
        
        Args:
            title: 会话标题
            
        Returns:
            新创建的会话ID
        """
        session_id = str(uuid.uuid4())
        now = datetime.now().isoformat()
        
        session_data = {
            "id": session_id,
            "title": title,
            "created_at": now,
            "updated_at": now,
            "messages": []
        }
        
        # 保存到 original 目录
        original_file = self.original_dir / f"{session_id}.json"
        with open(original_file, "w", encoding="utf-8") as f:
            json.dump(session_data, f, ensure_ascii=False, indent=2)
        
        # 同时创建 efficient 版本
        efficient_file = self.efficient_dir / f"{session_id}.json"
        with open(efficient_file, "w", encoding="utf-8") as f:
            json.dump(session_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"会话创建成功: {session_id}")
        return session_id
    
    def delete_session(self, session_id: str) -> bool:
        """
        删除会话
        
        Args:
            session_id: 会话ID
            
        Returns:
            是否成功删除
        """
        original_file = self.original_dir / f"{session_id}.json"
        efficient_file = self.efficient_dir / f"{session_id}.json"
        
        deleted = False
        
        if original_file.exists():
            original_file.unlink()
            deleted = True
        
        if efficient_file.exists():
            efficient_file.unlink()
            deleted = True
        
        if deleted:
            logger.info(f"会话删除成功: {session_id}")
        
        return deleted
    
    def list_sessions(self) -> List[Dict[str, Any]]:
        """
        获取所有会话列表
        
        Returns:
            会话列表
        """
        sessions = []
        
        for session_file in self.original_dir.glob("*.json"):
            try:
                with open(session_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                sessions.append({
                    "id": data.get("id", session_file.stem),
                    "title": data.get("title", "未命名会话"),
                    "created_at": data.get("created_at", ""),
                    "updated_at": data.get("updated_at", ""),
                    "message_count": len(data.get("messages", []))
                })
            except Exception as e:
                logger.warning(f"读取会话文件失败 {session_file}: {e}")
                continue
        
        # 按更新时间倒序排序
        sessions.sort(key=lambda x: x["updated_at"], reverse=True)
        
        return sessions
