"""Sessions API - 会话管理接口

实现会话的创建、读取、更新、删除 (CRUD) 操作
以及对话压缩功能
"""
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from utils.logger import get_logger

logger = get_logger("SessionsAPI")

router = APIRouter(prefix="/sessions", tags=["sessions"])

# 会话存储路径
BASE_DIR = Path(__file__).parent.parent.resolve()
SESSIONS_DIR = BASE_DIR / "sessions"
ORIGINAL_DIR = SESSIONS_DIR / "original"
EFFICIENT_DIR = SESSIONS_DIR / "efficient"


def ensure_sessions_dir():
    """确保会话目录存在"""
    ORIGINAL_DIR.mkdir(parents=True, exist_ok=True)
    EFFICIENT_DIR.mkdir(parents=True, exist_ok=True)


# ============ 数据模型 ============

class Session(BaseModel):
    """会话模型"""
    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int = 0


class SessionListResponse(BaseModel):
    """会话列表响应"""
    sessions: List[Session]


class SessionCreateResponse(BaseModel):
    """创建会话响应"""
    id: str
    title: str
    created_at: str
    updated_at: str


class SessionUpdateRequest(BaseModel):
    """更新会话请求"""
    title: str = Field(..., min_length=1, max_length=100, description="会话标题")


class Message(BaseModel):
    """消息模型"""
    role: str  # user, assistant, system
    content: str
    timestamp: Optional[str] = None
    compress_round: Optional[int] = None


class SessionHistory(BaseModel):
    """会话历史记录"""
    id: str
    title: str
    messages: List[Dict[str, Any]]
    created_at: str
    updated_at: str


class CompressPreviewResponse(BaseModel):
    """压缩预览响应"""
    can_compress: bool
    original_count: int
    new_messages_count: int
    preview_summary: Optional[str] = None


class CompressExecuteResponse(BaseModel):
    """压缩执行响应"""
    success: bool
    compressed_count: int
    compressed_rounds: int
    new_message_count: int


# ============ API 端点 ============

@router.get("", response_model=SessionListResponse)
async def list_sessions():
    """获取所有会话列表"""
    logger.info("获取会话列表")
    ensure_sessions_dir()
    
    sessions = []
    
    # 读取 original 目录中的所有会话文件
    for session_file in ORIGINAL_DIR.glob("*.json"):
        try:
            with open(session_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            session = Session(
                id=data.get("id", session_file.stem),
                title=data.get("title", "未命名会话"),
                created_at=data.get("created_at", ""),
                updated_at=data.get("updated_at", ""),
                message_count=len(data.get("messages", []))
            )
            sessions.append(session)
        except Exception as e:
            logger.warning(f"读取会话文件失败 {session_file}: {e}")
            continue
    
    # 按更新时间倒序排序
    sessions.sort(key=lambda x: x.updated_at, reverse=True)
    
    logger.info(f"返回 {len(sessions)} 个会话")
    return SessionListResponse(sessions=sessions)


@router.post("", response_model=SessionCreateResponse)
async def create_session():
    """创建新会话"""
    logger.info("创建新会话")
    ensure_sessions_dir()
    
    session_id = str(uuid.uuid4())
    now = datetime.now().isoformat()
    
    session_data = {
        "id": session_id,
        "title": "新对话",
        "created_at": now,
        "updated_at": now,
        "messages": []
    }
    
    # 保存到 original 目录
    original_file = ORIGINAL_DIR / f"{session_id}.json"
    with open(original_file, "w", encoding="utf-8") as f:
        json.dump(session_data, f, ensure_ascii=False, indent=2)
    
    # 同时创建 efficient 版本（空会话）
    efficient_file = EFFICIENT_DIR / f"{session_id}.json"
    with open(efficient_file, "w", encoding="utf-8") as f:
        json.dump(session_data, f, ensure_ascii=False, indent=2)
    
    logger.info(f"会话创建成功: {session_id}")
    return SessionCreateResponse(
        id=session_id,
        title="新对话",
        created_at=now,
        updated_at=now
    )


@router.get("/{session_id}/history", response_model=SessionHistory)
async def get_session_history(session_id: str):
    """获取会话历史记录"""
    logger.info(f"获取会话历史: {session_id}")
    
    original_file = ORIGINAL_DIR / f"{session_id}.json"
    
    if not original_file.exists():
        logger.warning(f"会话不存在: {session_id}")
        raise HTTPException(status_code=404, detail="会话不存在")
    
    try:
        with open(original_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        return SessionHistory(
            id=data.get("id", session_id),
            title=data.get("title", "未命名会话"),
            messages=data.get("messages", []),
            created_at=data.get("created_at", ""),
            updated_at=data.get("updated_at", "")
        )
    except Exception as e:
        logger.error(f"读取会话历史失败: {e}")
        raise HTTPException(status_code=500, detail=f"读取会话失败: {str(e)}")


@router.put("/{session_id}")
async def update_session(session_id: str, request: SessionUpdateRequest):
    """更新会话（重命名）"""
    logger.info(f"更新会话: {session_id}, 新标题: {request.title}")
    
    original_file = ORIGINAL_DIR / f"{session_id}.json"
    
    if not original_file.exists():
        logger.warning(f"会话不存在: {session_id}")
        raise HTTPException(status_code=404, detail="会话不存在")
    
    try:
        # 更新 original 文件
        with open(original_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        data["title"] = request.title
        data["updated_at"] = datetime.now().isoformat()
        
        with open(original_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        # 同步更新 efficient 文件
        efficient_file = EFFICIENT_DIR / f"{session_id}.json"
        if efficient_file.exists():
            with open(efficient_file, "r", encoding="utf-8") as f:
                efficient_data = json.load(f)
            efficient_data["title"] = request.title
            efficient_data["updated_at"] = data["updated_at"]
            with open(efficient_file, "w", encoding="utf-8") as f:
                json.dump(efficient_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"会话重命名成功: {session_id}")
        return {"success": True, "id": session_id, "title": request.title}
    
    except Exception as e:
        logger.error(f"更新会话失败: {e}")
        raise HTTPException(status_code=500, detail=f"更新会话失败: {str(e)}")


@router.delete("/{session_id}")
async def delete_session(session_id: str):
    """删除会话"""
    logger.info(f"删除会话: {session_id}")
    
    original_file = ORIGINAL_DIR / f"{session_id}.json"
    efficient_file = EFFICIENT_DIR / f"{session_id}.json"
    
    deleted = False
    
    if original_file.exists():
        original_file.unlink()
        deleted = True
    
    if efficient_file.exists():
        efficient_file.unlink()
        deleted = True
    
    if not deleted:
        logger.warning(f"会话不存在: {session_id}")
        raise HTTPException(status_code=404, detail="会话不存在")
    
    logger.info(f"会话删除成功: {session_id}")
    return {"success": True, "id": session_id}


# ============ 压缩相关 API ============

@router.get("/{session_id}/compress/preview", response_model=CompressPreviewResponse)
async def get_compress_preview(session_id: str):
    """获取对话压缩预览"""
    logger.info(f"获取压缩预览: {session_id}")
    
    original_file = ORIGINAL_DIR / f"{session_id}.json"
    
    if not original_file.exists():
        logger.warning(f"会话不存在: {session_id}")
        raise HTTPException(status_code=404, detail="会话不存在")
    
    try:
        with open(original_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        messages = data.get("messages", [])
        
        # 简单压缩策略：保留压缩轮次较低的消息和最近的消息
        # 实际项目中可能需要更复杂的压缩逻辑
        can_compress = len(messages) > 10  # 超过10条消息才考虑压缩
        
        new_messages_count = len(messages)
        if can_compress:
            # 模拟压缩：保留系统消息、最近5条用户/助手对话，以及压缩后的摘要
            new_messages_count = 5 + 2  # 摘要 + 最近5条
        
        return CompressPreviewResponse(
            can_compress=can_compress,
            original_count=len(messages),
            new_messages_count=new_messages_count,
            preview_summary="将压缩旧对话，保留关键信息" if can_compress else None
        )
    
    except Exception as e:
        logger.error(f"获取压缩预览失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取压缩预览失败: {str(e)}")


@router.post("/{session_id}/compress", response_model=CompressExecuteResponse)
async def execute_compress(session_id: str):
    """执行对话压缩"""
    logger.info(f"执行对话压缩: {session_id}")
    
    original_file = ORIGINAL_DIR / f"{session_id}.json"
    efficient_file = EFFICIENT_DIR / f"{session_id}.json"
    
    if not original_file.exists():
        logger.warning(f"会话不存在: {session_id}")
        raise HTTPException(status_code=404, detail="会话不存在")
    
    try:
        with open(original_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        messages = data.get("messages", [])
        original_count = len(messages)
        
        if original_count <= 10:
            return CompressExecuteResponse(
                success=True,
                compressed_count=0,
                compressed_rounds=0,
                new_message_count=original_count
            )
        
        # 简单的压缩实现：保留系统消息和最近5轮对话
        compressed_messages = []
        compressed_rounds = 0
        
        # 添加系统消息（如果有）
        for msg in messages:
            if msg.get("role") == "system":
                compressed_messages.append(msg)
        
        # 保留最近5轮对话
        recent_messages = [msg for msg in messages if msg.get("role") != "system"]
        recent_messages = recent_messages[-10:]  # 最近5轮（每轮2条消息）
        compressed_messages.extend(recent_messages)
        
        compressed_count = original_count - len(compressed_messages)
        compressed_rounds = compressed_count // 2  # 估算压缩的对话轮次
        
        # 更新 efficient 文件
        efficient_data = {
            "id": session_id,
            "title": data.get("title", "未命名会话"),
            "created_at": data.get("created_at", ""),
            "updated_at": datetime.now().isoformat(),
            "messages": compressed_messages,
            "compressed": True,
            "original_message_count": original_count
        }
        
        with open(efficient_file, "w", encoding="utf-8") as f:
            json.dump(efficient_data, f, ensure_ascii=False, indent=2)
        
        # 更新 original 文件的更新时间
        data["updated_at"] = efficient_data["updated_at"]
        with open(original_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"对话压缩完成: {session_id}, 原消息数: {original_count}, 新消息数: {len(compressed_messages)}")
        
        return CompressExecuteResponse(
            success=True,
            compressed_count=compressed_count,
            compressed_rounds=compressed_rounds,
            new_message_count=len(compressed_messages)
        )
    
    except Exception as e:
        logger.error(f"执行压缩失败: {e}")
        raise HTTPException(status_code=500, detail=f"执行压缩失败: {str(e)}")