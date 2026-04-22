"""Mission API - 任务执行接口"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import uuid

from core.mission_manager import mission_manager
from graph.agent import agent_manager
from utils.logger import get_logger

logger = get_logger("MissionAPI")
router = APIRouter(prefix="/missions", tags=["missions"])


def state_to_uppercase(state: str) -> str:
    """将小写状态转换为大写状态（前端兼容）"""
    return state.upper()


def datetime_to_iso(dt) -> Optional[str]:
    """将 datetime 对象转换为 ISO 字符串"""
    if dt is None:
        return None
    return dt.isoformat()


class MissionExecuteRequest(BaseModel):
    """Mission 执行请求"""
    mission_id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8], description="Mission ID")
    target: str = Field(..., description="目标地址 (如 172.18.0.2)")
    message: str = Field(..., description="用户消息")
    history: List[Dict[str, Any]] = Field(default_factory=list, description="对话历史")
    network_name: Optional[str] = Field(None, description="自定义网络名称")


class MissionExecuteResponse(BaseModel):
    """Mission 执行响应"""
    mission_id: str
    status: str
    message: str
    session_id: Optional[str] = None


class MissionStatusResponse(BaseModel):
    """Mission 状态响应"""
    mission_id: str
    target: str
    state: str
    progress: float = 0.0
    created_at: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error_message: Optional[str] = None


class MissionSummaryResponse(BaseModel):
    """Mission 简要信息响应"""
    id: str
    target: str
    state: str
    createdAt: Optional[str] = None


class MissionListResponse(BaseModel):
    """Mission 列表响应"""
    missions: List[MissionSummaryResponse]


@router.post("/execute", response_model=MissionExecuteResponse)
async def execute_mission(request: MissionExecuteRequest):
    """执行渗透测试 Mission

    创建沙箱并执行 Agent 任务
    """
    logger.info(f"Mission 执行请求: mission_id={request.mission_id}, target={request.target}")

    if not request.target:
        raise HTTPException(status_code=400, detail="目标地址不能为空")

    session_id = f"mission-{request.mission_id}"

    try:
        async def agent_callback():
            result_text = ""
            async for event in agent_manager.astream(
                message=request.message,
                session_id=session_id,
                history=request.history
            ):
                if event.get("type") == "done":
                    result_text = event.get("data", {}).get("content", "")
            return result_text

        mission_id = await mission_manager.submit({
            "mission_id": request.mission_id,
            "target": request.target,
            "agent_callback": agent_callback,
            "network_name": request.network_name
        })

        return MissionExecuteResponse(
            mission_id=mission_id,
            status="pending",
            message="Mission 已提交到队列",
            session_id=session_id
        )

    except ValueError as e:
        logger.error(f"Mission 提交失败: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Mission 执行失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{mission_id}")
async def destroy_mission(mission_id: str):
    """销毁/取消 Mission"""
    logger.info(f"取消 Mission: mission_id={mission_id}")
    success = await mission_manager.cancel(mission_id)
    return {"mission_id": mission_id, "destroyed": success}


@router.get("/{mission_id}/target")
async def get_mission_target(mission_id: str):
    """获取 Mission 目标"""
    status = await mission_manager.get_status(mission_id)
    if status is None:
        raise HTTPException(status_code=404, detail="Mission 不存在")
    return {"mission_id": mission_id, "target": status.target}


@router.get("", response_model=MissionListResponse)
async def list_active_missions(status: str = "active"):
    """获取任务列表
    
    Args:
        status: 任务状态筛选，支持 "active", "all", "queue"
    
    Returns:
        任务列表
    """
    logger.info(f"获取任务列表, status={status}")
    
    if status == "queue":
        missions = await mission_manager.list_queue()
    elif status == "all":
        missions = await mission_manager.list_all()
    else:
        missions = await mission_manager.list_active()
    
    mission_list = [
        MissionSummaryResponse(
            id=m.mission_id,
            target=m.target,
            state=state_to_uppercase(m.state),
            createdAt=datetime_to_iso(m.created_at)
        )
        for m in missions
    ]
    
    return MissionListResponse(missions=mission_list)


@router.get("/queue", response_model=MissionListResponse)
async def list_queue():
    """获取队列中的任务列表（PENDING 状态）"""
    logger.info("获取队列任务列表")
    
    missions = await mission_manager.list_queue()
    
    mission_list = [
        MissionSummaryResponse(
            id=m.mission_id,
            target=m.target,
            state=state_to_uppercase(m.state),
            createdAt=datetime_to_iso(m.created_at)
        )
        for m in missions
    ]
    
    return MissionListResponse(missions=mission_list)


@router.get("/{mission_id}", response_model=MissionStatusResponse)
async def get_mission_status(mission_id: str):
    """获取 Mission 状态"""
    logger.info(f"获取 Mission 状态: mission_id={mission_id}")
    status = await mission_manager.get_status(mission_id)
    
    if status is None:
        raise HTTPException(status_code=404, detail="Mission 不存在或已结束")
    
    return MissionStatusResponse(
        mission_id=status.mission_id,
        target=status.target,
        state=state_to_uppercase(status.state),
        progress=status.progress,
        created_at=datetime_to_iso(status.created_at),
        started_at=datetime_to_iso(status.started_at),
        completed_at=datetime_to_iso(status.completed_at),
        error_message=status.error_message
    )
