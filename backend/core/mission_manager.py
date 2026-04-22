"""并发任务管理器 - 支持3并发控制的 Mission 生命周期管理

该模块提供 MissionManager 类，用于管理多个 Mission 的并发执行：
- 最大3个并发 Mission
- 超出限制的 Mission 进入队列等待
- 每个 Mission 使用独立的 Docker 网络
- 完整的生命周期管理：PENDING → RUNNING → COMPLETED/FAILED/CANCELLED → CLEANUP
"""

import asyncio
import atexit
import signal
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Coroutine, Dict, List, Optional, Set

import sys
import os

# 添加 backend 到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from docker_sandbox import SandboxManager, MissionSandbox, SandboxCreateError
from graph.mission_runner import MissionRunner
from graph.mission_context import set_current_sandbox, reset_current_sandbox
from utils.logger import get_logger

logger = get_logger("MissionManager")


class MissionState(Enum):
    """Mission 状态枚举"""
    PENDING = "pending"           # 等待执行
    RUNNING = "running"           # 运行中
    COMPLETED = "completed"       # 已完成
    FAILED = "failed"             # 执行失败
    CANCELLED = "cancelled"       # 已取消
    CLEANING_UP = "cleaning_up"   # 清理中


@dataclass
class MissionStatus:
    """Mission 完整状态信息"""
    mission_id: str
    state: str                          # PENDING, RUNNING, COMPLETED, FAILED, CANCELLED
    progress: float = 0.0               # 0-100
    target: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    result: Optional[Dict[str, Any]] = None


@dataclass
class MissionSummary:
    """Mission 简要信息"""
    mission_id: str
    target: str
    state: str
    created_at: datetime


class Mission:
    """单个 Mission 的包装类
    
    管理单个 Mission 的生命周期，包括：
    - 状态流转
    - 沙箱创建和销毁
    - MissionRunner 调用
    - 取消信号处理
    """
    
    def __init__(
        self,
        mission_id: str,
        target: str,
        agent_callback: Callable[[], Coroutine[Any, Any, Any]],
        config: Dict[str, Any]
    ):
        self.mission_id = mission_id
        self.target = target
        self.agent_callback = agent_callback
        self.config = config
        
        self.status = MissionStatus(
            mission_id=mission_id,
            state=MissionState.PENDING.value,
            target=target
        )
        
        self._cancelled: bool = False
        self._cancel_event: asyncio.Event = asyncio.Event()
        self._sandbox: Optional[MissionSandbox] = None
        self._sandbox_manager = SandboxManager()
        self._runner = MissionRunner()
        
    @property
    def is_cancelled(self) -> bool:
        """检查是否已取消"""
        return self._cancelled
    
    def cancel(self) -> bool:
        """标记 Mission 为取消状态"""
        if self.status.state in (MissionState.COMPLETED.value, MissionState.FAILED.value, MissionState.CANCELLED.value):
            return False
        
        self._cancelled = True
        self._cancel_event.set()
        self.status.state = MissionState.CANCELLED.value
        self.status.completed_at = datetime.now()
        logger.info(f"Mission {self.mission_id} 已标记为取消")
        return True
    
    async def run(self) -> MissionStatus:
        """执行 Mission
        
        这是 Mission 的主要执行方法，在独立的协程中运行。
        处理状态流转：RUNNING → COMPLETED/FAILED/CANCELLED
        """
        self.status.state = MissionState.RUNNING.value
        self.status.started_at = datetime.now()
        self.status.progress = 0.0
        
        logger.info(f"Mission {self.mission_id} 开始执行, target={self.target}")
        
        try:
            # 检查是否已取消
            if self._cancelled:
                logger.info(f"Mission {self.mission_id} 在开始执行前已被取消")
                return self.status
            
            # 使用 MissionRunner 执行 Mission
            result = await self._runner.run_mission(
                mission_id=self.mission_id,
                target=self.target,
                agent_callback=self._agent_callback_wrapper
            )
            
            # 检查是否被取消
            if self._cancelled:
                self.status.state = MissionState.CANCELLED.value
                self.status.error_message = "Mission was cancelled"
            elif result.get("status") == "success":
                self.status.state = MissionState.COMPLETED.value
                self.status.progress = 100.0
                self.status.result = result
                logger.info(f"Mission {self.mission_id} 执行成功")
            else:
                self.status.state = MissionState.FAILED.value
                self.status.error_message = result.get("error", "Unknown error")
                logger.error(f"Mission {self.mission_id} 执行失败: {self.status.error_message}")
            
        except Exception as e:
            if self._cancelled:
                self.status.state = MissionState.CANCELLED.value
                self.status.error_message = f"Mission was cancelled: {e}"
            else:
                self.status.state = MissionState.FAILED.value
                self.status.error_message = str(e)
                logger.exception(f"Mission {self.mission_id} 执行异常")
        
        finally:
            # 更新完成时间
            self.status.completed_at = datetime.now()
            
            # 清理沙箱
            await self._cleanup()
        
        return self.status
    
    async def _agent_callback_wrapper(self) -> Any:
        """包装 agent_callback，支持取消检查"""
        # 检查取消事件
        if self._cancel_event.is_set():
            raise asyncio.CancelledError("Mission cancelled")
        
        # 执行实际的 agent 回调
        result = await self.agent_callback()
        
        # 再次检查取消
        if self._cancel_event.is_set():
            raise asyncio.CancelledError("Mission cancelled")
        
        return result
    
    async def _cleanup(self):
        """清理 Mission 资源"""
        self.status.state = MissionState.CLEANING_UP.value
        logger.info(f"Mission {self.mission_id} 开始清理资源")
        
        try:
            # 调用 MissionRunner 的销毁方法
            self._runner.destroy_mission(self.mission_id, force=True)
            logger.info(f"Mission {self.mission_id} 资源清理完成")
        except Exception as e:
            logger.error(f"Mission {self.mission_id} 资源清理失败: {e}")


class MissionManager:
    """并发任务管理器
    
    管理多个 Mission 的并发执行，支持：
    - 最大3个并发 Mission
    - 超出限制的 Mission 进入队列等待
    - 完整的生命周期管理
    - 优雅关闭
    
    使用示例：
        manager = MissionManager()
        
        # 提交任务
        mission_id = await manager.submit({
            "target": "192.168.1.1",
            "agent_callback": my_agent_callback
        })
        
        # 查询状态
        status = await manager.get_status(mission_id)
        
        # 取消任务
        success = await manager.cancel(mission_id)
        
        # 列出活跃任务
        active_missions = await manager.list_active()
    """
    
    _instance: Optional["MissionManager"] = None
    _lock: asyncio.Lock = asyncio.Lock()
    
    MAX_CONCURRENT: int = 3  # 最大并发数
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        # Mission 存储
        self._missions: Dict[str, Mission] = {}           # mission_id -> Mission
        self._mission_futures: Dict[str, asyncio.Task] = {}  # mission_id -> Task
        
        # 队列管理
        self._pending_queue: asyncio.Queue[str] = asyncio.Queue()  # 等待执行的 mission_id 队列
        
        # 并发控制
        self._semaphore: asyncio.Semaphore = asyncio.Semaphore(self.MAX_CONCURRENT)
        
        # 状态
        self._running: bool = True
        self._shutdown_event: asyncio.Event = asyncio.Event()
        
        # 队列处理器任务
        self._queue_processor_task: Optional[asyncio.Task] = None
        
        # 注册优雅关闭
        atexit.register(self._sync_shutdown)
        # Windows 上信号处理会干扰 uvicorn 热重载，只在非 Windows 系统上注册
        if sys.platform != "win32":
            signal.signal(signal.SIGTERM, self._signal_handler)
            signal.signal(signal.SIGINT, self._signal_handler)
        
        self._initialized = True
        logger.info(f"MissionManager 初始化完成，最大并发数: {self.MAX_CONCURRENT}")
    
    async def _start_queue_processor(self):
        """启动队列处理器"""
        if self._queue_processor_task is None or self._queue_processor_task.done():
            self._queue_processor_task = asyncio.create_task(self._process_queue())
            logger.debug("队列处理器已启动")
    
    async def _process_queue(self):
        """队列处理器 - 从队列中取出 Mission 并执行"""
        logger.info("队列处理器开始运行")
        
        while self._running:
            try:
                # 等待队列中的 Mission
                mission_id = await asyncio.wait_for(
                    self._pending_queue.get(),
                    timeout=1.0
                )
                
                mission = self._missions.get(mission_id)
                if mission is None or mission.is_cancelled:
                    logger.warning(f"Mission {mission_id} 不存在或已取消，跳过")
                    continue
                
                # 使用信号量控制并发
                asyncio.create_task(self._execute_with_semaphore(mission))
                
            except asyncio.TimeoutError:
                # 超时继续循环，检查 _running 状态
                continue
            except Exception as e:
                logger.error(f"队列处理器异常: {e}")
        
        logger.info("队列处理器已停止")
    
    async def _execute_with_semaphore(self, mission: Mission):
        """使用信号量执行 Mission"""
        async with self._semaphore:
            if mission.is_cancelled:
                logger.info(f"Mission {mission.mission_id} 在执行前已被取消")
                return
            
            logger.info(f"Mission {mission.mission_id} 开始执行（当前并发数: {self._get_current_concurrent() + 1}）")
            
            # 创建 Mission 执行任务
            task = asyncio.create_task(mission.run())
            self._mission_futures[mission.mission_id] = task
            
            try:
                await task
            except asyncio.CancelledError:
                logger.info(f"Mission {mission.mission_id} 被取消")
            except Exception as e:
                logger.exception(f"Mission {mission.mission_id} 执行异常: {e}")
            finally:
                # 清理
                self._mission_futures.pop(mission.mission_id, None)
                
                # 如果 Mission 完成且状态是终态，可以清理
                if mission.status.state in (MissionState.COMPLETED.value, MissionState.FAILED.value, MissionState.CANCELLED.value):
                    logger.debug(f"Mission {mission.mission_id} 已达到终态，保留在内存中供查询")
    
    def _get_current_concurrent(self) -> int:
        """获取当前正在执行的 Mission 数量"""
        return self._semaphore._value - self.MAX_CONCURRENT
    
    async def submit(
        self,
        mission_config: Dict[str, Any]
    ) -> str:
        """提交新的 Mission
        
        Args:
            mission_config: Mission 配置，包含：
                - target: 目标地址 (必需)
                - agent_callback: Agent 执行回调协程 (必需)
                - mission_id: 可选的自定义 Mission ID
                - 其他配置参数
        
        Returns:
            mission_id: 分配的 Mission ID
        
        Raises:
            ValueError: 配置无效
        """
        # 验证配置
        target = mission_config.get("target")
        if not target:
            raise ValueError("mission_config 必须包含 'target'")
        
        agent_callback = mission_config.get("agent_callback")
        if not agent_callback or not asyncio.iscoroutinefunction(agent_callback):
            raise ValueError("mission_config 必须包含有效的 'agent_callback' 协程函数")
        
        # 生成或获取 Mission ID
        mission_id = mission_config.get("mission_id", f"mission_{uuid.uuid4().hex[:12]}")
        
        # 检查是否已存在
        if mission_id in self._missions:
            existing = self._missions[mission_id]
            if existing.status.state in (MissionState.COMPLETED.value, MissionState.FAILED.value, MissionState.CANCELLED.value):
                logger.info(f"Mission {mission_id} 已处于终态，允许重新提交")
            else:
                raise ValueError(f"Mission {mission_id} 已存在且正在运行")
        
        # 创建 Mission 实例
        mission = Mission(
            mission_id=mission_id,
            target=target,
            agent_callback=agent_callback,
            config=mission_config
        )
        
        self._missions[mission_id] = mission
        
        # 启动队列处理器（如果未启动）
        await self._start_queue_processor()
        
        # 将 Mission 加入队列
        await self._pending_queue.put(mission_id)
        logger.info(f"Mission {mission_id} 已提交到队列")
        
        return mission_id
    
    async def cancel(self, mission_id: str) -> bool:
        """取消 Mission
        
        Args:
            mission_id: Mission ID
        
        Returns:
            是否成功取消
        """
        mission = self._missions.get(mission_id)
        if mission is None:
            logger.warning(f"Mission {mission_id} 不存在，无法取消")
            return False
        
        # 标记取消
        cancelled = mission.cancel()
        if not cancelled:
            return False
        
        # 如果正在运行，取消任务
        task = self._mission_futures.get(mission_id)
        if task and not task.done():
            task.cancel()
            logger.info(f"Mission {mission_id} 的执行任务已取消")
        
        return True
    
    async def get_status(self, mission_id: str) -> Optional[MissionStatus]:
        """获取 Mission 状态
        
        Args:
            mission_id: Mission ID
        
        Returns:
            MissionStatus 或 None（如果不存在）
        """
        mission = self._missions.get(mission_id)
        if mission is None:
            return None
        return mission.status
    
    async def list_active(self) -> List[MissionSummary]:
        """列出活跃的 Mission（RUNNING 状态）
        
        Returns:
            活跃 Mission 列表
        """
        active = []
        for mission in self._missions.values():
            if mission.status.state == MissionState.RUNNING.value:
                active.append(MissionSummary(
                    mission_id=mission.mission_id,
                    target=mission.target,
                    state=mission.status.state,
                    created_at=mission.status.created_at
                ))
        return active
    
    async def list_queue(self) -> List[MissionSummary]:
        """列出队列中的 Mission（PENDING 状态）
        
        Returns:
            队列中 Mission 列表
        """
        queue_list = []
        for mission in self._missions.values():
            if mission.status.state == MissionState.PENDING.value:
                queue_list.append(MissionSummary(
                    mission_id=mission.mission_id,
                    target=mission.target,
                    state=mission.status.state,
                    created_at=mission.status.created_at
                ))
        # 按创建时间排序
        queue_list.sort(key=lambda x: x.created_at)
        return queue_list
    
    async def list_all(self) -> List[MissionSummary]:
        """列出所有 Mission
        
        Returns:
            所有 Mission 列表
        """
        return [
            MissionSummary(
                mission_id=mission.mission_id,
                target=mission.target,
                state=mission.status.state,
                created_at=mission.status.created_at
            )
            for mission in self._missions.values()
        ]
    
    async def shutdown(self, wait: bool = True, timeout: float = 30.0):
        """优雅关闭
        
        Args:
            wait: 是否等待所有任务完成
            timeout: 等待超时时间（秒）
        """
        logger.info(f"开始关闭 MissionManager (wait={wait}, timeout={timeout})")
        self._running = False
        
        # 停止队列处理器
        if self._queue_processor_task and not self._queue_processor_task.done():
            self._queue_processor_task.cancel()
            try:
                await self._queue_processor_task
            except asyncio.CancelledError:
                pass
        
        if wait:
            # 取消队列中的任务
            pending_missions = [mid for mid, m in self._missions.items() 
                               if m.status.state == MissionState.PENDING.value]
            for mission_id in pending_missions:
                await self.cancel(mission_id)
            
            # 等待运行中的任务完成
            running_tasks = list(self._mission_futures.values())
            if running_tasks:
                logger.info(f"等待 {len(running_tasks)} 个运行中的 Mission 完成...")
                try:
                    await asyncio.wait_for(
                        asyncio.gather(*running_tasks, return_exceptions=True),
                        timeout=timeout
                    )
                except asyncio.TimeoutError:
                    logger.warning(f"等待 Mission 完成超时，强制取消")
                    for task in running_tasks:
                        if not task.done():
                            task.cancel()
        else:
            # 取消所有任务
            for mission_id, task in self._mission_futures.items():
                if not task.done():
                    task.cancel()
                    await self.cancel(mission_id)
        
        self._shutdown_event.set()
        logger.info("MissionManager 已关闭")
    
    def _sync_shutdown(self):
        """同步关闭（用于 atexit 和信号处理）"""
        logger.info("同步关闭 MissionManager")
        self._running = False
        
        # 取消所有运行中的任务
        for mission_id, mission in self._missions.items():
            if mission.status.state == MissionState.RUNNING.value:
                mission.cancel()
                # 调用 SandboxManager 清理
                try:
                    SandboxManager().destroy_sandbox(mission_id, force=True)
                except Exception as e:
                    logger.error(f"清理 {mission_id} 失败: {e}")
    
    def _signal_handler(self, signum, frame):
        """信号处理"""
        sig_name = signal.Signals(signum).name
        logger.info(f"收到信号 {sig_name}，开始优雅关闭")
        self._sync_shutdown()


# 全局 MissionManager 实例
mission_manager = MissionManager()


async def main():
    """测试代码"""
    async def dummy_agent():
        await asyncio.sleep(2)
        return {"status": "success"}
    
    manager = MissionManager()
    
    # 提交5个任务测试并发控制
    mission_ids = []
    for i in range(5):
        mid = await manager.submit({
            "target": f"192.168.1.{i+1}",
            "agent_callback": dummy_agent
        })
        mission_ids.append(mid)
        print(f"提交 Mission: {mid}")
    
    # 查看状态
    await asyncio.sleep(1)
    print("\n活跃任务:", await manager.list_active())
    print("队列任务:", await manager.list_queue())
    
    # 等待所有完成
    await asyncio.sleep(10)
    print("\n所有任务状态:")
    for mid in mission_ids:
        status = await manager.get_status(mid)
        print(f"  {mid}: {status.state}")
    
    await manager.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
