"""证据收集工具 - 渗透测试步骤和结果记录

根据 SOUL.md 要求: "所有测试步骤和结果必须记录在 evidence/ 目录中"
"""
import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, Literal
from dataclasses import dataclass, asdict

import sys
backend_dir = Path(__file__).parent.parent
if str(backend_dir) not in sys.path:
    sys.path.append(str(backend_dir))

from utils.logger import get_logger

logger = get_logger("EvidenceTool")

# 证据类型定义
EvidenceType = Literal[
    "text",
    "command_output",
    "screenshot",
    "shell_session",
    "nmap_scan",
    "exploit",
    "vulnerability_confirmed"  # 新增：漏洞确认证据
]

# 风险等级枚举
RiskLevel = Literal["critical", "high", "medium", "low", "info"]

# 危害等级枚举
HarmLevel = Literal["数据泄露", "服务器被控", "业务中断", "权限绕过", "信息泄露"]

# Mission 证据根目录（与工具工作目录保持一致）
MISSIONS_DIR = Path(__file__).parent.parent / "workspace" / "missions"


@dataclass
class EvidenceEntry:
    """证据条目数据结构"""
    timestamp: str
    step_name: str
    evidence_type: str
    content: str
    command: Optional[str] = None
    exit_code: Optional[int] = None
    duration: Optional[float] = None
    is_root: bool = False  # 标记是否为root权限证据
    metadata: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return asdict(self)


class EvidenceCollector:
    """证据收集器 - 管理单个 Mission 的证据"""
    
    def __init__(self, mission_id: str):
        self.mission_id = mission_id
        self.evidence_dir = MISSIONS_DIR / mission_id / "evidence"
        self.report_dir = MISSIONS_DIR / mission_id / "report"
        self.index_file = self.evidence_dir / "index.json"
        self.shell_log_file = self.evidence_dir / "shell_log.txt"
        self._entries: list = []
        
        # 确保目录存在
        self._ensure_directories()
        
        # 加载现有索引
        self._load_index()
    
    def _ensure_directories(self):
        """创建证据目录结构"""
        # 创建主目录
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        self.report_dir.mkdir(parents=True, exist_ok=True)
        
        # 创建阶段子目录
        (self.evidence_dir / "recon").mkdir(exist_ok=True)
        (self.evidence_dir / "exploit").mkdir(exist_ok=True)
        (self.evidence_dir / "post").mkdir(exist_ok=True)
        
        logger.debug(f"证据目录已创建: {self.evidence_dir}")
    
    def _load_index(self):
        """加载证据索引"""
        if self.index_file.exists():
            try:
                with open(self.index_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self._entries = data.get("entries", [])
                logger.debug(f"已加载证据索引: {len(self._entries)} 条记录")
            except Exception as e:
                logger.warning(f"加载证据索引失败: {e}")
                self._entries = []
        else:
            # 初始化新的索引文件
            self._save_index()
    
    def _save_index(self):
        """保存证据索引"""
        try:
            index_data = {
                "mission_id": self.mission_id,
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "entry_count": len(self._entries),
                "entries": self._entries
            }
            with open(self.index_file, "w", encoding="utf-8") as f:
                json.dump(index_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存证据索引失败: {e}")
    
    def _check_root_access(self, content: str) -> bool:
        """检查内容是否包含 root 权限证据"""
        if not content:
            return False
        # 检查 uid=0 或 root 用户标识
        indicators = ["uid=0", "uid=0(root)", "euid=0", "root@", "# id", "whoami\nroot"]
        content_lower = content.lower()
        return any(indicator in content_lower for indicator in indicators)
    
    def _get_stage_dir(self, step_name: str) -> Path:
        """根据步骤名称确定阶段目录"""
        step_lower = step_name.lower()
        
        # 侦察阶段关键词
        recon_keywords = ["nmap", "recon", "scan", "discovery", "enum", "info"]
        # 利用阶段关键词
        exploit_keywords = ["exploit", "attack", "inject", "rce", "shell", "reverse"]
        # 后渗透阶段关键词
        post_keywords = ["post", "privesc", "lateral", "persist", "dump", "exfil"]
        
        if any(kw in step_lower for kw in recon_keywords):
            return self.evidence_dir / "recon"
        elif any(kw in step_lower for kw in exploit_keywords):
            return self.evidence_dir / "exploit"
        elif any(kw in step_lower for kw in post_keywords):
            return self.evidence_dir / "post"
        else:
            return self.evidence_dir
    
    def save_evidence(
        self,
        step_name: str,
        content: str,
        evidence_type: EvidenceType = "text",
        command: Optional[str] = None,
        exit_code: Optional[int] = None,
        duration: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """保存证据
        
        Args:
            step_name: 步骤名称，如 "nmap_scan", "exploit_success"
            content: 证据内容
            evidence_type: 证据类型 (text, command_output, screenshot, shell_session, nmap_scan, exploit)
            command: 执行的命令（如果是命令输出）
            exit_code: 命令退出码
            duration: 执行耗时
            metadata: 额外的元数据
            
        Returns:
            保存的证据文件路径
        """
        timestamp = datetime.now().isoformat()
        
        # 检查是否为 root 权限证据
        is_root = self._check_root_access(content)
        if is_root:
            logger.warning(f"检测到 ROOT 权限证据! Mission: {self.mission_id}, Step: {step_name}")
        
        # 创建证据条目
        entry = EvidenceEntry(
            timestamp=timestamp,
            step_name=step_name,
            evidence_type=evidence_type,
            content=content[:10000] if content else "",  # 限制内容长度
            command=command,
            exit_code=exit_code,
            duration=duration,
            is_root=is_root,
            metadata=metadata or {}
        )
        
        # 生成文件名
        safe_step_name = "".join(c if c.isalnum() or c in "_-" else "_" for c in step_name)
        hash_suffix = hashlib.md5(f"{timestamp}{step_name}".encode()).hexdigest()[:8]
        filename = f"{safe_step_name}_{hash_suffix}.json"
        
        # 确定保存目录
        stage_dir = self._get_stage_dir(step_name)
        evidence_file = stage_dir / filename
        
        # 保存证据文件
        try:
            with open(evidence_file, "w", encoding="utf-8") as f:
                json.dump(entry.to_dict(), f, ensure_ascii=False, indent=2)
            logger.info(f"证据已保存: {evidence_file.name} [{evidence_type}]")
        except Exception as e:
            logger.error(f"保存证据文件失败: {e}")
            return ""
        
        # 更新索引
        entry_summary = {
            "timestamp": timestamp,
            "step_name": step_name,
            "evidence_type": evidence_type,
            "filename": str(evidence_file.relative_to(self.evidence_dir)),
            "is_root": is_root,
            "has_command": command is not None,
            "exit_code": exit_code
        }
        
        # 如果是漏洞证据，添加关键字段到索引（便于快速查询）
        if evidence_type == "vulnerability_confirmed" and metadata:
            entry_summary["vulnerability_id"] = metadata.get("vulnerability_id")
            entry_summary["vulnerability_name"] = metadata.get("vulnerability_name")
            entry_summary["risk_level"] = metadata.get("risk_level")
            entry_summary["target"] = metadata.get("target") or metadata.get("location", {}).get("target")
        self._entries.append(entry_summary)
        self._save_index()
        
        # 如果是 shell_session 或包含 root 证据，追加到 shell_log.txt
        if evidence_type == "shell_session" or is_root or command:
            self._append_to_shell_log(entry, str(evidence_file.relative_to(self.evidence_dir)))
        
        return str(evidence_file)
    
    def _append_to_shell_log(self, entry: EvidenceEntry, filename: str):
        """追加到 shell_log.txt"""
        try:
            with open(self.shell_log_file, "a", encoding="utf-8") as f:
                f.write(f"\n{'='*60}\n")
                f.write(f"[时间] {entry.timestamp}\n")
                f.write(f"[步骤] {entry.step_name}\n")
                f.write(f"[类型] {entry.evidence_type}\n")
                f.write(f"[文件] {filename}\n")
                
                if entry.is_root:
                    f.write(f"[权限] ROOT ACCESS DETECTED!\n")
                
                if entry.command:
                    f.write(f"[命令] {entry.command}\n")
                if entry.exit_code is not None:
                    f.write(f"[退出码] {entry.exit_code}\n")
                if entry.duration:
                    f.write(f"[耗时] {entry.duration:.2f}s\n")
                
                f.write(f"[输出]\n{entry.content}\n")
                
        except Exception as e:
            logger.error(f"追加 shell_log 失败: {e}")
    
    def generate_summary(self) -> str:
        """生成证据摘要报告"""
        summary_lines = [
            "=" * 60,
            "渗透测试证据摘要报告",
            "=" * 60,
            f"Mission ID: {self.mission_id}",
            f"生成时间: {datetime.now().isoformat()}",
            f"总证据数: {len(self._entries)}",
            "",
            "证据列表:",
            "-" * 60
        ]
        
        # 统计各类型证据
        type_counts = {}
        root_evidence = []
        vulnerability_evidence = []
        
        for entry in self._entries:
            ev_type = entry.get("evidence_type", "unknown")
            type_counts[ev_type] = type_counts.get(ev_type, 0) + 1
            
            if entry.get("is_root"):
                root_evidence.append(entry)
            
            # 收集漏洞证据
            if ev_type == "vulnerability_confirmed":
                vulnerability_evidence.append(entry)
        
        # 按类型统计
        for ev_type, count in sorted(type_counts.items()):
            summary_lines.append(f"  {ev_type}: {count}")
        
        # Root 权限证据
        if root_evidence:
            summary_lines.extend([
                "",
                "⚠️ ROOT 权限获取证据:",
                "-" * 60
            ])
            for entry in root_evidence:
                summary_lines.append(f"  [{entry['timestamp']}] {entry['step_name']}")
                summary_lines.append(f"    文件: {entry['filename']}")
        
        # 漏洞证据统计
        if vulnerability_evidence:
            summary_lines.extend([
                "",
                "🚨 漏洞发现统计:",
                "-" * 60
            ])
            
            # 按风险等级统计
            risk_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
            for entry in vulnerability_evidence:
                metadata = entry.get("metadata", {})
                risk = metadata.get("risk_level", "unknown")
                if risk in risk_counts:
                    risk_counts[risk] += 1
            
            risk_labels = {
                "critical": "严重",
                "high": "高危",
                "medium": "中危",
                "low": "低危",
                "info": "信息型"
            }
            
            for risk, count in risk_counts.items():
                if count > 0:
                    summary_lines.append(f"  {risk_labels[risk]}: {count}")
            
            summary_lines.append(f"  总计: {len(vulnerability_evidence)}")
            
            # 漏洞列表
            summary_lines.extend([
                "",
                "漏洞详情:",
                "-" * 60
            ])
            for entry in vulnerability_evidence:
                metadata = entry.get("metadata", {})
                vuln_id = metadata.get("vulnerability_id", "N/A")
                vuln_name = metadata.get("vulnerability_name", "N/A")
                risk = metadata.get("risk_level", "unknown")
                summary_lines.append(f"  [{vuln_id}] {vuln_name} ({risk})")
        
        # 详细时间线
        summary_lines.extend([
            "",
            "详细时间线:",
            "-" * 60
        ])
        for entry in sorted(self._entries, key=lambda x: x.get("timestamp", "")):
            root_mark = " [ROOT]" if entry.get("is_root") else ""
            summary_lines.append(
                f"[{entry.get('timestamp', 'N/A')}] {entry.get('step_name', 'N/A')}"
                f" ({entry.get('evidence_type', 'unknown')}){root_mark}"
            )
        
        summary_lines.append("\n" + "=" * 60)
        
        summary_text = "\n".join(summary_lines)
        
        # 保存摘要报告
        summary_file = self.report_dir / "evidence_summary.txt"
        try:
            with open(summary_file, "w", encoding="utf-8") as f:
                f.write(summary_text)
            logger.info(f"证据摘要已生成: {summary_file}")
        except Exception as e:
            logger.error(f"保存证据摘要失败: {e}")
        
        return summary_text


# 全局收集器缓存
_collectors: Dict[str, EvidenceCollector] = {}


def get_evidence_collector(mission_id: str) -> EvidenceCollector:
    """获取指定 Mission 的证据收集器
    
    Args:
        mission_id: Mission ID
        
    Returns:
        EvidenceCollector 实例
    """
    if mission_id not in _collectors:
        _collectors[mission_id] = EvidenceCollector(mission_id)
    return _collectors[mission_id]


def save_evidence(
    mission_id: str,
    step_name: str,
    content: str,
    evidence_type: EvidenceType = "text",
    command: Optional[str] = None,
    exit_code: Optional[int] = None,
    duration: Optional[float] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> str:
    """保存证据（便捷函数）
    
    Args:
        mission_id: Mission ID
        step_name: 步骤名称
        content: 证据内容
        evidence_type: 证据类型
        command: 执行的命令
        exit_code: 命令退出码
        duration: 执行耗时
        metadata: 额外元数据
        
    Returns:
        保存的证据文件路径
    """
    try:
        collector = get_evidence_collector(mission_id)
        return collector.save_evidence(
            step_name=step_name,
            content=content,
            evidence_type=evidence_type,
            command=command,
            exit_code=exit_code,
            duration=duration,
            metadata=metadata
        )
    except Exception as e:
        logger.error(f"保存证据失败 [{mission_id}]: {e}")
        return ""


def generate_evidence_summary(mission_id: str) -> str:
    """生成证据摘要报告
    
    Args:
        mission_id: Mission ID
        
    Returns:
        摘要报告文本
    """
    try:
        collector = get_evidence_collector(mission_id)
        return collector.generate_summary()
    except Exception as e:
        logger.error(f"生成证据摘要失败 [{mission_id}]: {e}")
        return ""


def initialize_evidence_directory(mission_id: str) -> Path:
    """初始化证据目录结构（用于 Mission 启动时）
    
    Args:
        mission_id: Mission ID
        
    Returns:
        证据目录路径
    """
    collector = get_evidence_collector(mission_id)
    
    # 记录 Mission 启动证据
    collector.save_evidence(
        step_name="mission_start",
        content=f"Mission {mission_id} 启动，证据收集系统初始化完成",
        evidence_type="text",
        metadata={"action": "initialize"}
    )
    
    logger.info(f"证据目录已初始化: {collector.evidence_dir}")
    return collector.evidence_dir


def save_vulnerability_evidence(
    mission_id: str,
    vulnerability_id: str,
    vulnerability_name: str,
    risk_level: RiskLevel,
    location: Dict[str, Any],
    principle: str,
    reproduce_steps: list,
    impact_scope: str,
    harm_level: HarmLevel,
    content: str,
    command: Optional[str] = None,
    target: Optional[str] = None,
    cve_id: Optional[str] = None
) -> str:
    """保存漏洞验证证据（用于报告生成）
    
    Args:
        mission_id: Mission ID
        vulnerability_id: 漏洞ID，如 "VL-20240330-001"
        vulnerability_name: 漏洞名称，如 "Tomcat PUT方法RCE"
        risk_level: 风险等级 (critical/high/medium/low/info)
        location: 漏洞位置信息，格式:
            {
                "target": "192.168.1.1",
                "port": 8080,
                "path": "/manager/html",
                "url": "http://192.168.1.1:8080/manager"
            }
        principle: 漏洞原理说明
        reproduce_steps: 复现步骤列表，如 ["步骤1", "步骤2"]
        impact_scope: 影响范围描述
        harm_level: 危害等级 (数据泄露/服务器被控/业务中断/权限绕过/信息泄露)
        content: 测试证据内容（命令回显或请求/响应）
        command: 执行的命令（可选）
        target: 目标地址（可选，用于补充location）
        cve_id: CVE编号（可选）
        
    Returns:
        保存的证据文件路径
    """
    try:
        collector = get_evidence_collector(mission_id)
        
        # 构造完整的metadata
        metadata = {
            "vulnerability_id": vulnerability_id,
            "vulnerability_name": vulnerability_name,
            "risk_level": risk_level,
            "location": location,
            "principle": principle,
            "reproduce_steps": reproduce_steps,
            "impact_scope": impact_scope,
            "harm_level": harm_level,
        }
        
        # 添加可选字段
        if target:
            metadata["target"] = target
        if cve_id:
            metadata["cve_id"] = cve_id
            
        return collector.save_evidence(
            step_name=f"vulnerability_confirmed_{vulnerability_id}",
            content=content,
            evidence_type="vulnerability_confirmed",
            command=command,
            metadata=metadata
        )
    except Exception as e:
        logger.error(f"保存漏洞证据失败 [{mission_id}]: {e}")
        return ""


def cleanup_collector(mission_id: str):
    """清理收集器缓存"""
    if mission_id in _collectors:
        # 生成最终摘要
        try:
            _collectors[mission_id].generate_summary()
        except Exception as e:
            logger.warning(f"生成最终摘要失败: {e}")
        
        del _collectors[mission_id]
        logger.debug(f"已清理证据收集器: {mission_id}")
