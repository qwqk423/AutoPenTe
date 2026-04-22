"""Mission 执行器 - 连接沙箱和 Agent"""
from typing import Optional, Callable, Awaitable
from contextvars import copy_context
import asyncio
from utils.logger import get_logger
from docker_sandbox import SandboxManager, SandboxCreateError
from graph.mission_context import set_current_sandbox, reset_current_sandbox

# 导入证据收集工具
try:
    from tools.evidence_tool import initialize_evidence_directory, generate_evidence_summary, cleanup_collector
    EVIDENCE_ENABLED = True
except ImportError:
    EVIDENCE_ENABLED = False
    logger = get_logger("MissionRunner")
    logger.warning("证据收集工具未加载")

logger = get_logger("MissionRunner")


class MissionRunner:
    """Mission 执行器"""

    def __init__(self):
        self.sandbox_manager = SandboxManager()
        self._active_missions: dict[str, str] = {}

    async def run_mission(
        self,
        mission_id: str,
        target: str,
        agent_callback: Callable[[], Awaitable],
        network_name: Optional[str] = None
    ) -> dict:
        """执行 Mission

        Args:
            mission_id: Mission ID
            target: 目标地址 (如 172.18.0.2)
            agent_callback: Agent 执行回调
            network_name: 可选的网络名称

        Returns:
            执行结果
        """
        sandbox = None
        token = None

        try:
            # 1. 初始化证据目录
            if EVIDENCE_ENABLED:
                logger.info(f"初始化证据目录 mission_id={mission_id}")
                evidence_dir = initialize_evidence_directory(mission_id)
                logger.debug(f"证据目录已创建: {evidence_dir}")

            logger.info(f"创建沙箱 mission_id={mission_id}, target={target}")
            sandbox = self.sandbox_manager.create_sandbox(
                mission_id=mission_id,
                target=target,
                network_name=network_name
            )

            logger.info(f"设置沙箱上下文 mission_id={mission_id}")
            token = set_current_sandbox(sandbox)
            self._active_missions[mission_id] = target

            logger.info(f"执行 Agent 回调 mission_id={mission_id}")
            result = await agent_callback()

            logger.info(f"Mission 完成 mission_id={mission_id}")
            
            # 生成证据摘要
            if EVIDENCE_ENABLED:
                summary = generate_evidence_summary(mission_id)
                logger.info(f"证据摘要已生成，共 {len(summary.split(chr(10)))} 行")
            
            return {
                "status": "success",
                "mission_id": mission_id,
                "target": target,
                "result": result
            }

        except SandboxCreateError as e:
            logger.error(f"沙箱创建失败: {e}")
            if EVIDENCE_ENABLED:
                from tools.evidence_tool import save_evidence
                save_evidence(
                    mission_id=mission_id,
                    step_name="mission_error",
                    content=f"沙箱创建失败: {e}",
                    evidence_type="text",
                    metadata={"error_type": "sandbox_create_failed"}
                )
            return {
                "status": "error",
                "error": f"沙箱创建失败: {e}"
            }

        except Exception as e:
            logger.error(f"Mission 执行失败: {e}")
            if EVIDENCE_ENABLED:
                from tools.evidence_tool import save_evidence
                save_evidence(
                    mission_id=mission_id,
                    step_name="mission_error",
                    content=f"Mission 执行失败: {e}",
                    evidence_type="text",
                    metadata={"error_type": "execution_failed"}
                )
            return {
                "status": "error",
                "error": str(e)
            }

        finally:
            if token:
                logger.info(f"清理沙箱上下文 mission_id={mission_id}")
                reset_current_sandbox(token)

            if mission_id in self._active_missions:
                del self._active_missions[mission_id]
            
            # 清理证据收集器
            if EVIDENCE_ENABLED:
                cleanup_collector(mission_id)

    def destroy_mission(self, mission_id: str, force: bool = True) -> bool:
        """销毁 Mission"""
        if mission_id in self._active_missions:
            del self._active_missions[mission_id]
        return self.sandbox_manager.destroy_sandbox(mission_id, force=force)

    def get_mission_target(self, mission_id: str) -> Optional[str]:
        """获取 Mission 目标"""
        return self._active_missions.get(mission_id)

    def list_active_missions(self) -> list[dict]:
        """获取所有活跃任务列表
        
        Returns:
            活跃任务列表，每个任务包含 id, target 等信息
        """
        missions = []
        for mission_id, target in self._active_missions.items():
            missions.append({
                "id": mission_id,
                "target": target,
                "state": "RUNNING",
                "createdAt": None  # 当前没有存储创建时间
            })
        logger.info(f"返回活跃任务列表: {len(missions)} 个任务")
        return missions


mission_runner = MissionRunner()
