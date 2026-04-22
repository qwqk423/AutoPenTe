"""验证代理 - 漏洞验证的核心组件

提供多种验证策略的实现，包括：
- 交互式验证（命令执行、输出匹配）
- DNSLog 验证（外带数据验证）
- 文件上传验证
"""

import asyncio
import re
import time
import uuid
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, TYPE_CHECKING
from datetime import datetime

# 避免循环导入
if TYPE_CHECKING:
    from docker_sandbox import MissionSandbox, ExecutionResult

from models.verification_result import (
    VerificationResult,
    VerificationRequest,
    VerificationMethod,
    EvidenceItem,
)
from utils.logger import get_logger

logger = get_logger("VerificationAgent")


class BaseVerificationStrategy(ABC):
    """验证策略抽象基类"""

    @abstractmethod
    async def verify(self, request: VerificationRequest, sandbox: "MissionSandbox") -> VerificationResult:
        """执行验证

        Args:
            request: 验证请求
            sandbox: MissionSandbox 实例

        Returns:
            VerificationResult: 验证结果
        """
        pass

    @abstractmethod
    def can_handle(self, request: VerificationRequest) -> bool:
        """判断是否能处理该验证请求

        Args:
            request: 验证请求

        Returns:
            bool: 是否能处理
        """
        pass

    def _calculate_confidence(self, match_score: float, response_time: float = 0) -> float:
        """计算置信度

        Args:
            match_score: 匹配得分 (0-1)
            response_time: 响应时间（秒）

        Returns:
            float: 置信度 (0-1)
        """
        # 基础置信度基于匹配得分
        confidence = match_score * 0.8

        # 响应时间奖励（快速响应增加置信度）
        if 0 < response_time < 1:
            confidence += 0.1
        elif 0 < response_time < 3:
            confidence += 0.05

        return min(confidence, 1.0)


class InteractiveVerificationStrategy(BaseVerificationStrategy):
    """交互式验证策略

    通过执行命令并检查输出来验证漏洞，如：
    - whoami 命令
    - id 命令（检测 uid=）
    - 特定字符串匹配
    """

    def __init__(self):
        self.logger = get_logger("InteractiveVerification")

    def can_handle(self, request: VerificationRequest) -> bool:
        return request.verification_type == VerificationMethod.INTERACTIVE

    async def verify(self, request: VerificationRequest, sandbox: "MissionSandbox") -> VerificationResult:
        """执行交互式验证"""
        start_time = time.time()
        evidence_list: List[EvidenceItem] = []
        error_message: Optional[str] = None
        confirmed = False
        confidence = 0.0

        try:
            # 获取参数
            command = request.payload or request.parameters.get("command", "whoami")
            expected_pattern = request.parameters.get("expected_pattern", "")
            check_uid = request.parameters.get("check_uid", False)
            timeout = request.timeout_seconds

            self.logger.info(f"执行交互式验证: {command}")

            # 在 sandbox 中执行命令
            loop = asyncio.get_event_loop()
            result: "ExecutionResult" = await loop.run_in_executor(
                None,
                lambda: sandbox.exec(command, timeout=timeout)
            )

            # 记录执行结果作为证据
            evidence_list.append(EvidenceItem(
                type="command",
                content=result.stdout,
                description=f"执行命令: {command} (exit_code: {result.exit_code})"
            ))

            if result.exit_code != 0:
                error_message = f"命令执行失败: {result.stderr}"
                self.logger.warning(error_message)
            else:
                output = result.stdout

                # 检查 uid= 模式
                if check_uid:
                    uid_pattern = r"uid=(\d+)\(([^)]+)\)"
                    uid_match = re.search(uid_pattern, output)
                    if uid_match:
                        confirmed = True
                        confidence = self._calculate_confidence(1.0, result.duration)
                        evidence_list.append(EvidenceItem(
                            type="response",
                            content=f"UID: {uid_match.group(1)}, User: {uid_match.group(2)}",
                            description="检测到 UID 信息"
                        ))

                # 检查预期模式
                elif expected_pattern:
                    if expected_pattern in output:
                        confirmed = True
                        confidence = self._calculate_confidence(1.0, result.duration)
                    elif re.search(expected_pattern, output):
                        confirmed = True
                        confidence = self._calculate_confidence(0.9, result.duration)
                    else:
                        confidence = 0.1

                # 简单命令执行成功（如 whoami 有输出）
                elif output.strip():
                    confirmed = True
                    confidence = self._calculate_confidence(0.7, result.duration)

        except asyncio.TimeoutError:
            error_message = f"验证超时 ({request.timeout_seconds}s)"
            self.logger.error(error_message)
        except Exception as e:
            error_message = f"验证异常: {str(e)}"
            self.logger.exception("交互式验证失败")

        duration_ms = int((time.time() - start_time) * 1000)

        return VerificationResult(
            confirmed=confirmed,
            confidence=confidence,
            evidence=evidence_list,
            method=VerificationMethod.INTERACTIVE.value,
            timestamp=datetime.utcnow(),
            duration_ms=duration_ms,
            error_message=error_message
        )


class DNSLogVerificationStrategy(BaseVerificationStrategy):
    """DNSLog 验证策略（预留接口）

    通过 DNS 外带数据验证漏洞，原理：
    1. 生成唯一子域名
    2. 发送包含该域名的 payload
    3. 检查 DNS 查询记录

    注意：当前为预留实现，返回模拟数据
    """

    def __init__(self):
        self.logger = get_logger("DNSLogVerification")
        # 模拟 DNS 记录存储
        self._mock_dns_records: Dict[str, datetime] = {}

    def can_handle(self, request: VerificationRequest) -> bool:
        return request.verification_type == VerificationMethod.DNSLOG

    def _generate_subdomain(self) -> str:
        """生成唯一子域名"""
        unique_id = uuid.uuid4().hex[:8]
        return f"{unique_id}.dnslog.example.com"

    async def verify(self, request: VerificationRequest, sandbox: "MissionSandbox") -> VerificationResult:
        """执行 DNSLog 验证（预留接口）"""
        start_time = time.time()
        evidence_list: List[EvidenceItem] = []
        error_message: Optional[str] = None
        confirmed = False
        confidence = 0.0

        try:
            # 生成唯一子域名
            subdomain = self._generate_subdomain()
            self.logger.info(f"生成 DNSLog 子域名: {subdomain}")

            evidence_list.append(EvidenceItem(
                type="command",
                content=subdomain,
                description="生成的 DNSLog 子域名"
            ))

            # 构建 payload（如果未提供）
            payload = request.payload
            if payload and "{dnslog}" in payload:
                payload = payload.replace("{dnslog}", subdomain)
            elif not payload:
                # 默认 payload：尝试通过 curl 或 ping 触发 DNS 查询
                payload = f"curl http://{subdomain} || ping -c 1 {subdomain}"

            evidence_list.append(EvidenceItem(
                type="command",
                content=payload,
                description="DNSLog 验证 payload"
            ))

            # 执行 payload（在 sandbox 中）
            timeout = request.timeout_seconds
            loop = asyncio.get_event_loop()
            result: "ExecutionResult" = await loop.run_in_executor(
                None,
                lambda: sandbox.exec(payload, timeout=timeout)
            )

            evidence_list.append(EvidenceItem(
                type="response",
                content=result.stdout,
                description=f"Payload 执行结果 (exit_code: {result.exit_code})"
            ))

            # 检查 DNS 记录（预留接口 - 模拟实现）
            # 实际实现中，这里应该调用 DNSLog 服务 API
            dns_record_found = await self._check_dns_record(subdomain)

            if dns_record_found:
                confirmed = True
                confidence = 0.95
                evidence_list.append(EvidenceItem(
                    type="response",
                    content=f"DNS 查询记录: {subdomain}",
                    description="检测到 DNS 外带查询"
                ))
            else:
                # 模拟：50% 概率检测到（用于测试）
                if request.parameters.get("mock_success", False):
                    confirmed = True
                    confidence = 0.8
                    evidence_list.append(EvidenceItem(
                        type="response",
                        content=f"[模拟] DNS 查询记录: {subdomain}",
                        description="[模拟] 检测到 DNS 外带查询"
                    ))
                else:
                    confidence = 0.3
                    evidence_list.append(EvidenceItem(
                        type="response",
                        content="未检测到 DNS 查询记录（DNSLog 服务未配置）",
                        description="DNSLog 验证无响应"
                    ))

        except asyncio.TimeoutError:
            error_message = f"DNSLog 验证超时 ({request.timeout_seconds}s)"
            self.logger.error(error_message)
        except Exception as e:
            error_message = f"DNSLog 验证异常: {str(e)}"
            self.logger.exception("DNSLog 验证失败")

        duration_ms = int((time.time() - start_time) * 1000)

        return VerificationResult(
            confirmed=confirmed,
            confidence=confidence,
            evidence=evidence_list,
            method=VerificationMethod.DNSLOG.value,
            timestamp=datetime.utcnow(),
            duration_ms=duration_ms,
            error_message=error_message
        )

    async def _check_dns_record(self, subdomain: str) -> bool:
        """检查 DNS 记录（预留接口）

        实际实现应该调用 DNSLog 服务（如 CEYE、DNSLog.cn 等）的 API

        Args:
            subdomain: 子域名

        Returns:
            bool: 是否检测到 DNS 查询
        """
        # TODO: 集成实际的 DNSLog 服务
        # 示例：
        # async with aiohttp.ClientSession() as session:
        #     async with session.get(f"https://api.dnslog.service/records?domain={subdomain}") as resp:
        #         data = await resp.json()
        #         return len(data.get("records", [])) > 0

        self.logger.info(f"[预留] 检查 DNS 记录: {subdomain}")
        return False


class FileUploadVerificationStrategy(BaseVerificationStrategy):
    """文件上传验证策略

    通过上传测试文件并验证其可访问性来确认漏洞
    """

    def __init__(self):
        self.logger = get_logger("FileUploadVerification")

    def can_handle(self, request: VerificationRequest) -> bool:
        return request.verification_type == VerificationMethod.FILE_UPLOAD

    async def verify(self, request: VerificationRequest, sandbox: "MissionSandbox") -> VerificationResult:
        """执行文件上传验证"""
        start_time = time.time()
        evidence_list: List[EvidenceItem] = []
        error_message: Optional[str] = None
        confirmed = False
        confidence = 0.0

        try:
            # 获取参数
            upload_command = request.payload or request.parameters.get("upload_command", "")
            verify_url = request.parameters.get("verify_url", "")
            verify_command = request.parameters.get("verify_command", "")
            expected_content = request.parameters.get("expected_content", "")
            timeout = request.timeout_seconds

            if not upload_command:
                error_message = "缺少上传命令"
                self.logger.error(error_message)
                return VerificationResult(
                    confirmed=False,
                    confidence=0.0,
                    evidence=evidence_list,
                    method=VerificationMethod.FILE_UPLOAD.value,
                    timestamp=datetime.utcnow(),
                    duration_ms=int((time.time() - start_time) * 1000),
                    error_message=error_message
                )

            self.logger.info(f"执行文件上传验证")

            # 步骤 1: 执行上传
            loop = asyncio.get_event_loop()
            upload_result: "ExecutionResult" = await loop.run_in_executor(
                None,
                lambda: sandbox.exec(upload_command, timeout=timeout)
            )

            evidence_list.append(EvidenceItem(
                type="command",
                content=upload_result.stdout,
                description=f"文件上传命令执行 (exit_code: {upload_result.exit_code})"
            ))

            if upload_result.exit_code != 0:
                error_message = f"文件上传失败: {upload_result.stderr}"
                self.logger.warning(error_message)
            else:
                # 步骤 2: 验证文件可访问
                verify_cmd = verify_command
                if not verify_cmd and verify_url:
                    verify_cmd = f"curl -s {verify_url}"

                if verify_cmd:
                    await asyncio.sleep(0.5)  # 等待文件写入

                    verify_result: "ExecutionResult" = await loop.run_in_executor(
                        None,
                        lambda: sandbox.exec(verify_cmd, timeout=timeout)
                    )

                    evidence_list.append(EvidenceItem(
                        type="response",
                        content=verify_result.stdout,
                        description="文件访问验证结果"
                    ))

                    if verify_result.exit_code == 0:
                        response = verify_result.stdout

                        # 检查预期内容
                        if expected_content:
                            if expected_content in response:
                                confirmed = True
                                confidence = self._calculate_confidence(1.0, verify_result.duration)
                            else:
                                confidence = 0.4
                        else:
                            # 只要返回 200 就认为是成功
                            confirmed = True
                            confidence = self._calculate_confidence(0.8, verify_result.duration)

        except asyncio.TimeoutError:
            error_message = f"文件上传验证超时 ({request.timeout_seconds}s)"
            self.logger.error(error_message)
        except Exception as e:
            error_message = f"文件上传验证异常: {str(e)}"
            self.logger.exception("文件上传验证失败")

        duration_ms = int((time.time() - start_time) * 1000)

        return VerificationResult(
            confirmed=confirmed,
            confidence=confidence,
            evidence=evidence_list,
            method=VerificationMethod.FILE_UPLOAD.value,
            timestamp=datetime.utcnow(),
            duration_ms=duration_ms,
            error_message=error_message
        )


class VerificationAgent:
    """验证代理主类

    管理多种验证策略，自动选择合适的策略执行验证
    """

    def __init__(self):
        self.strategies: List[BaseVerificationStrategy] = []
        self.logger = get_logger("VerificationAgent")
        self._register_default_strategies()

    def _register_default_strategies(self) -> None:
        """注册默认的验证策略"""
        self.register_strategy(InteractiveVerificationStrategy())
        self.register_strategy(DNSLogVerificationStrategy())
        self.register_strategy(FileUploadVerificationStrategy())

    def register_strategy(self, strategy: BaseVerificationStrategy) -> None:
        """注册验证策略

        Args:
            strategy: 验证策略实例
        """
        self.strategies.append(strategy)
        self.logger.info(f"注册验证策略: {strategy.__class__.__name__}")

    async def verify(
        self,
        request: VerificationRequest,
        sandbox: "MissionSandbox"
    ) -> VerificationResult:
        """执行验证，自动选择合适的策略

        Args:
            request: 验证请求
            sandbox: MissionSandbox 实例

        Returns:
            VerificationResult: 验证结果
        """
        # 查找合适的策略
        for strategy in self.strategies:
            if strategy.can_handle(request):
                self.logger.info(f"使用策略 {strategy.__class__.__name__} 进行验证")
                return await strategy.verify(request, sandbox)

        # 没有合适的策略
        error_msg = f"未找到处理 {request.verification_type.value} 的验证策略"
        self.logger.error(error_msg)
        return VerificationResult(
            confirmed=False,
            confidence=0.0,
            evidence=[],
            method="unknown",
            timestamp=datetime.utcnow(),
            duration_ms=0,
            error_message=error_msg
        )

    async def verify_interactive(
        self,
        target: str,
        command: str,
        expected_pattern: str,
        sandbox: "MissionSandbox",
        vulnerability_id: str = "interactive_check",
        timeout: int = 30,
        check_uid: bool = False
    ) -> VerificationResult:
        """便捷方法：交互式验证

        Args:
            target: 目标地址
            command: 执行命令
            expected_pattern: 预期匹配模式
            sandbox: MissionSandbox 实例
            vulnerability_id: 漏洞ID
            timeout: 超时时间（秒）
            check_uid: 是否检查 uid=

        Returns:
            VerificationResult: 验证结果
        """
        request = VerificationRequest(
            vulnerability_id=vulnerability_id,
            target=target,
            verification_type=VerificationMethod.INTERACTIVE,
            payload=command,
            parameters={
                "expected_pattern": expected_pattern,
                "check_uid": check_uid,
            },
            timeout_seconds=timeout
        )
        return await self.verify(request, sandbox)

    async def verify_file_upload(
        self,
        target: str,
        upload_command: str,
        sandbox: "MissionSandbox",
        verify_url: str = "",
        verify_command: str = "",
        expected_content: str = "",
        vulnerability_id: str = "file_upload_check",
        timeout: int = 30
    ) -> VerificationResult:
        """便捷方法：文件上传验证

        Args:
            target: 目标地址
            upload_command: 上传命令
            sandbox: MissionSandbox 实例
            verify_url: 验证URL
            verify_command: 验证命令
            expected_content: 预期内容
            vulnerability_id: 漏洞ID
            timeout: 超时时间（秒）

        Returns:
            VerificationResult: 验证结果
        """
        request = VerificationRequest(
            vulnerability_id=vulnerability_id,
            target=target,
            verification_type=VerificationMethod.FILE_UPLOAD,
            payload=upload_command,
            parameters={
                "verify_url": verify_url,
                "verify_command": verify_command,
                "expected_content": expected_content,
            },
            timeout_seconds=timeout
        )
        return await self.verify(request, sandbox)