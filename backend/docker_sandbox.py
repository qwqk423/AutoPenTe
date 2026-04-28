"""Docker 沙箱控制器 - Mission 生命周期管理"""
import atexit
import signal
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Literal
from pathlib import Path

import docker
from docker.errors import NotFound, APIError

from utils.logger import get_logger

logger = get_logger("DockerSandbox")


class SandboxCreateError(Exception):
    """创建沙箱失败"""
    pass


class ExecTimeoutError(Exception):
    """命令执行超时"""
    pass


class SandboxDestroyError(Exception):
    """清理沙箱失败"""
    pass


@dataclass
class ExecutionResult:
    """命令执行结果标准化返回"""
    stdout: str
    stderr: str
    exit_code: int
    duration: float
    structured: Optional[dict] = None

    def to_agent_view(self) -> str:
        """返回给 LangChain Agent 的字符串视图"""
        if self.structured:
            import json
            return json.dumps(self.structured, ensure_ascii=False)
        if self.exit_code != 0:
            return f"Error: {self.stderr[:2000]}"
        return self.stdout[:5000]


class MissionSandbox:
    """Mission 级沙箱上下文 - 封装单个 Mission 的容器操作"""

    def __init__(self, mission_id: str, container_id: str, network_name: str, client: docker.DockerClient):
        self.mission_id = mission_id
        self.container_id = container_id
        self.network_name = network_name
        self._client = client
        self._container = None

    @property
    def container(self):
        if self._container is None:
            self._container = self._client.containers.get(self.container_id)
        return self._container

    def exec(self, command: str, timeout: int = 60, workdir: str = "/tmp",
             parse_format: Literal["raw", "nmap", "json"] = "raw") -> ExecutionResult:
        """在容器内执行命令"""
        import threading
        import queue

        start_time = time.time()

        environment = {
            "TARGET_IP": self.mission_id.split("_")[0] if "_" in self.mission_id else "",
            "MISSION_ID": self.mission_id
        }

        result_queue = queue.Queue()
        exception_info = [None]

        def run_exec():
            try:
                result = self.container.exec_run(
                    ["/bin/sh", "-c", command],
                    workdir=workdir,
                    environment=environment,
                    demux=False
                )
                result_queue.put(result)
            except Exception as e:
                exception_info[0] = e
                result_queue.put(None)

        thread = threading.Thread(target=run_exec)
        thread.daemon = True
        thread.start()
        thread.join(timeout=timeout)

        duration = time.time() - start_time

        if thread.is_alive():
            return ExecutionResult(
                stdout="",
                stderr=f"Command timed out after {timeout}s",
                exit_code=-1,
                duration=timeout
            )

        if exception_info[0]:
            return ExecutionResult(
                stdout="",
                stderr=str(exception_info[0]),
                exit_code=-1,
                duration=duration
            )

        result = result_queue.get()
        if result is None:
            return ExecutionResult(
                stdout="",
                stderr="Unknown error",
                exit_code=-1,
                duration=duration
            )

        exit_code = result.exit_code
        stdout = result.output.decode("utf-8", errors="replace") if result.output else ""
        stderr = ""

        structured = None
        if parse_format == "nmap" and "nmap" in command:
            from parsers.nmap_parser import NmapParser
            structured = NmapParser.parse(stdout)

        return ExecutionResult(
            stdout=stdout,
            stderr=stderr,
            exit_code=exit_code,
            duration=duration,
            structured=structured
        )

    def is_alive(self) -> bool:
        """检查容器是否存活"""
        try:
            container = self._client.containers.get(self.container_id)
            return container.status == "running"
        except NotFound:
            return False

    def get_logs(self, tail: int = 100) -> str:
        """获取容器日志"""
        try:
            logs = self.container.logs(tail=tail).decode("utf-8", errors="replace")
            return logs
        except Exception as e:
            logger.error(f"获取日志失败: {e}")
            return ""

    def destroy(self, force: bool = True):
        """销毁容器和网络"""
        try:
            self.container.stop(timeout=5)
        except NotFound:
            pass
        except Exception as e:
            logger.warning(f"停止容器失败: {e}")

        try:
            self.container.remove(force=force)
        except NotFound:
            pass
        except Exception as e:
            logger.warning(f"删除容器失败: {e}")

        try:
            network = self._client.networks.get(self.network_name)
            if network.containers:
                network.disconnect(self.container_id, force=True)
            network.remove()
            logger.info(f"网络 {self.network_name} 已删除")
        except NotFound:
            pass
        except Exception as e:
            logger.warning(f"删除网络失败: {e}")


class SandboxManager:
    """沙箱管理器 - 单例模式，管理所有 Mission 生命周期"""

    _instance: Optional["SandboxManager"] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self._client = None
        self._sandboxes: Dict[str, MissionSandbox] = {}
        self._docker_available = False
        self._initialized = True

        try:
            self._client = docker.from_env()
            self._client.ping()
            self._docker_available = True
            logger.info("Docker 服务可用")
        except Exception as e:
            logger.warning(f"Docker 服务不可用: {e}，将使用主机模式执行命令")

        atexit.register(self._cleanup_all)
        # Windows 上信号处理会干扰 uvicorn 热重载，只在非 Windows 系统上注册
        import sys
        if sys.platform != "win32":
            signal.signal(signal.SIGTERM, self._cleanup_all)
            signal.signal(signal.SIGINT, self._cleanup_all)

        logger.info("SandboxManager 初始化完成")

    @property
    def docker_available(self) -> bool:
        return self._docker_available

    def _get_network_subnet(self, mission_id: str) -> str:
        """根据 mission_id 生成固定子网，避免随机分配冲突"""
        hash_val = hash(mission_id) % 50
        return f"172.20.{hash_val}.0/24"

    def create_sandbox(self, mission_id: str, target: str,
                       network_name: Optional[str] = None,
                       image: str = "pentest-controller:latest") -> MissionSandbox:
        """创建 Mission 沙箱"""

        if mission_id in self._sandboxes:
            logger.warning(f"Mission {mission_id} 已存在，返回现有沙箱")
            return self._sandboxes[mission_id]

        if not self._docker_available:
            sandbox = HostSandbox(mission_id, target)
            self._sandboxes[mission_id] = sandbox
            logger.info(f"Mission {mission_id} 使用主机模式沙箱")
            return sandbox

        if network_name is None:
            network_name = f"pentest-{mission_id}"

        try:
            existing_network = self._client.networks.get(network_name)
            logger.info(f"网络 {network_name} 已存在，复用之")
            network = existing_network
        except NotFound:
            subnet = self._get_network_subnet(mission_id)
            try:
                network = self._client.networks.create(
                    network_name,
                    driver="bridge",
                    ipam=docker.types.IPAMConfig(
                        pool_configs=[docker.types.IPAMPool(subnet=subnet)]
                    ),
                    labels={"mission_id": mission_id, "type": "pentest-sandbox"}
                )
                logger.info(f"创建网络 {network_name}, 子网 {subnet}")
            except APIError as e:
                raise SandboxCreateError(f"创建网络失败: {e}")

        try:
            container_name = f"ctrl-{mission_id}"
            try:
                existing = self._client.containers.get(container_name)
                existing.stop(timeout=5)
                existing.remove(force=True)
                logger.warning(f"已删除残留容器 {container_name}")
            except NotFound:
                pass

            container = self._client.containers.run(
                image=image,
                name=container_name,
                network=network_name,
                hostname="attacker",
                detach=True,
                tty=True,
                cap_drop=["ALL"],
                cap_add=["NET_RAW", "NET_BIND_SERVICE"],
                security_opt=["no-new-privileges:true"],
                mem_limit="512m",
                cpu_quota=100000,
                environment={
                    "TARGET_IP": target,
                    "MISSION_ID": mission_id
                }
            )

            container.reload()

            try:
                target_network = self._client.networks.get("pentest-test")
                target_network.connect(container.id)
                logger.info(f"沙箱加入 pentest-test 网络")
            except Exception as e:
                logger.warning(f"无法加入 pentest-test 网络: {e}")

            try:
                cve_network = self._client.networks.get("cve-2017-12615_default")
                cve_network.connect(container.id)
                logger.info(f"沙箱加入 cve-2017-12615_default 网络")
            except Exception as e:
                logger.warning(f"无法加入 cve-2017-12615_default 网络: {e}")

            time.sleep(1)

            for _ in range(5):
                try:
                    result = container.exec_run(["/bin/sh", "-c", "echo ok"])
                    if result.exit_code == 0:
                        break
                except Exception:
                    pass
                time.sleep(1)

            sandbox = MissionSandbox(mission_id, container.id, network_name, self._client)
            self._sandboxes[mission_id] = sandbox

            logger.info(f"Mission {mission_id} 沙箱创建成功: container={container.id}")
            return sandbox

        except Exception as e:
            logger.error(f"创建沙箱失败: {e}")
            try:
                network.remove()
            except Exception:
                pass
            raise SandboxCreateError(f"创建沙箱失败: {e}")

    def get_sandbox(self, mission_id: str) -> Optional[MissionSandbox]:
        """获取存活的 Sandbox 实例"""
        sandbox = self._sandboxes.get(mission_id)
        if sandbox and sandbox.is_alive():
            return sandbox
        if sandbox:
            del self._sandboxes[mission_id]
        return None

    def destroy_sandbox(self, mission_id: str, force: bool = True) -> bool:
        """销毁沙箱"""
        sandbox = self._sandboxes.pop(mission_id, None)
        if sandbox is None:
            logger.warning(f"Mission {mission_id} 不存在")
            return False

        try:
            sandbox.destroy(force=force)
            logger.info(f"Mission {mission_id} 沙箱已销毁")
            return True
        except Exception as e:
            logger.error(f"销毁沙箱失败: {e}")
            return False

    def list_active(self) -> List[str]:
        """列出所有活跃的 Mission ID"""
        active = []
        for mission_id in list(self._sandboxes.keys()):
            sandbox = self._sandboxes.get(mission_id)
            if sandbox and sandbox.is_alive():
                active.append(mission_id)
            else:
                del self._sandboxes[mission_id]
        return active

    def _cleanup_all(self, *args):
        """进程退出时强制清理所有沙箱"""
        logger.info("开始清理所有沙箱...")
        for mission_id in list(self._sandboxes.keys()):
            try:
                self.destroy_sandbox(mission_id, force=True)
            except Exception as e:
                logger.error(f"清理 {mission_id} 失败: {e}")
        logger.info("沙箱清理完成")


Sandbox = SandboxManager
