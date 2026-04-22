"""数据模型模块 - 定义系统核心数据结构"""

from .verification_result import (
    VerificationResult,
    VerificationRequest,
    VerificationMethod,
    EvidenceItem,
)

__all__ = [
    "VerificationResult",
    "VerificationRequest",
    "VerificationMethod",
    "EvidenceItem",
]