"""验证结果模型 - 定义漏洞验证相关的数据类型"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class VerificationMethod(Enum):
    """验证方法枚举"""
    INTERACTIVE = "interactive"          # 交互式验证（如执行 whoami）
    DNSLOG = "dnslog"                    # DNSLog 验证
    REVERSE_SHELL = "reverse_shell"      # 反弹shell验证
    FILE_UPLOAD = "file_upload"          # 文件上传验证
    ERROR_BASED = "error_based"          # 错误回显验证
    TIME_BASED = "time_based"            # 时间延迟验证
    BOOLEAN_BASED = "boolean_based"      # 布尔条件验证


@dataclass
class EvidenceItem:
    """证据项 - 记录验证过程中的证据"""
    type: str                              # 证据类型：screenshot/command/response/file
    content: str                           # 证据内容（文本或base64）
    description: str                       # 描述
    timestamp: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "type": self.type,
            "content": self.content,
            "description": self.description,
            "timestamp": self.timestamp.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EvidenceItem":
        """从字典创建实例"""
        return cls(
            type=data["type"],
            content=data["content"],
            description=data["description"],
            timestamp=datetime.fromisoformat(data["timestamp"]) if "timestamp" in data else datetime.utcnow(),
        )


@dataclass
class VerificationResult:
    """验证结果 - 包含漏洞验证的完整信息"""
    confirmed: bool                        # 是否确认漏洞存在
    confidence: float                      # 置信度 0-1
    evidence: List[EvidenceItem] = field(default_factory=list)
    method: str = ""                       # 验证方法
    timestamp: datetime = field(default_factory=datetime.utcnow)
    duration_ms: int = 0                   # 验证耗时（毫秒）
    error_message: Optional[str] = None    # 错误信息

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "confirmed": self.confirmed,
            "confidence": self.confidence,
            "evidence": [e.to_dict() for e in self.evidence],
            "method": self.method,
            "timestamp": self.timestamp.isoformat(),
            "duration_ms": self.duration_ms,
            "error_message": self.error_message,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VerificationResult":
        """从字典创建实例"""
        return cls(
            confirmed=data["confirmed"],
            confidence=data["confidence"],
            evidence=[EvidenceItem.from_dict(e) for e in data.get("evidence", [])],
            method=data.get("method", ""),
            timestamp=datetime.fromisoformat(data["timestamp"]) if "timestamp" in data else datetime.utcnow(),
            duration_ms=data.get("duration_ms", 0),
            error_message=data.get("error_message"),
        )

    def add_evidence(self, evidence_type: str, content: str, description: str) -> None:
        """添加证据"""
        self.evidence.append(EvidenceItem(
            type=evidence_type,
            content=content,
            description=description,
        ))

    @property
    def is_success(self) -> bool:
        """验证是否成功（无错误且已确认）"""
        return self.confirmed and self.error_message is None


@dataclass
class VerificationRequest:
    """验证请求 - 定义验证任务的参数"""
    vulnerability_id: str                  # 漏洞ID
    target: str                            # 目标地址
    verification_type: VerificationMethod  # 验证类型
    payload: Optional[str] = None          # 验证payload
    parameters: Dict[str, Any] = field(default_factory=dict)  # 额外参数
    timeout_seconds: int = 30              # 超时时间

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "vulnerability_id": self.vulnerability_id,
            "target": self.target,
            "verification_type": self.verification_type.value,
            "payload": self.payload,
            "parameters": self.parameters,
            "timeout_seconds": self.timeout_seconds,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VerificationRequest":
        """从字典创建实例"""
        return cls(
            vulnerability_id=data["vulnerability_id"],
            target=data["target"],
            verification_type=VerificationMethod(data.get("verification_type", "interactive")),
            payload=data.get("payload"),
            parameters=data.get("parameters", {}),
            timeout_seconds=data.get("timeout_seconds", 30),
        )