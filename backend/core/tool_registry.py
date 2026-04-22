"""工具注册表 - 动态 Skill 管理与发现

提供 Skill 的自动发现、手动注册、元数据缓存和查询功能。
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

import yaml

from utils.logger import get_logger

logger = get_logger("ToolRegistry")


@dataclass
class ParameterDef:
    """参数定义"""

    type: str  # string/int/bool/array
    required: bool = True
    default: Any = None
    description: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ParameterDef":
        """从字典创建参数定义"""
        return cls(
            type=data.get("type", "string"),
            required=data.get("required", True),
            default=data.get("default"),
            description=data.get("description", ""),
        )


@dataclass
class SkillMetadata:
    """Skill 元数据"""

    name: str  # 显示名称
    id: str  # 唯一标识
    category: str  # 类别：recon/exploit/post
    description: str  # 描述
    version: str  # 版本号
    author: Optional[str] = None  # 作者
    tags: list[str] = field(default_factory=list)  # 标签
    prerequisites: list[str] = field(default_factory=list)  # 前置条件
    parameters: dict[str, ParameterDef] = field(default_factory=dict)  # 参数定义
    created_at: datetime = field(default_factory=datetime.now)  # 创建时间
    updated_at: datetime = field(default_factory=datetime.now)  # 更新时间
    # 内部字段
    _source_path: Optional[Path] = None  # 源文件路径
    _file_mtime: float = 0.0  # 文件修改时间

    @classmethod
    def from_frontmatter(
        cls,
        frontmatter: dict[str, Any],
        source_path: Optional[Path] = None,
    ) -> "SkillMetadata":
        """从 frontmatter 创建 Skill 元数据"""
        # 解析参数定义
        params_data = frontmatter.get("parameters", {})
        parameters = {
            name: ParameterDef.from_dict(def_data)
            for name, def_data in params_data.items()
        }

        # 获取文件修改时间
        file_mtime = 0.0
        if source_path and source_path.exists():
            file_mtime = source_path.stat().st_mtime

        # 解析时间字段
        created_at = datetime.now()
        updated_at = datetime.now()
        if "created_at" in frontmatter:
            try:
                created_at = datetime.fromisoformat(frontmatter["created_at"])
            except (ValueError, TypeError):
                pass
        if "updated_at" in frontmatter:
            try:
                updated_at = datetime.fromisoformat(frontmatter["updated_at"])
            except (ValueError, TypeError):
                pass

        return cls(
            name=frontmatter.get("name", "Unnamed Skill"),
            id=frontmatter.get("id", ""),
            category=frontmatter.get("category", "unknown"),
            description=frontmatter.get("description", ""),
            version=frontmatter.get("version", "1.0.0"),
            author=frontmatter.get("author"),
            tags=frontmatter.get("tags", []),
            prerequisites=frontmatter.get("prerequisites", []),
            parameters=parameters,
            created_at=created_at,
            updated_at=updated_at,
            _source_path=source_path,
            _file_mtime=file_mtime,
        )

    def is_cache_valid(self) -> bool:
        """检查缓存是否有效（文件未修改）"""
        if not self._source_path or not self._source_path.exists():
            return False
        current_mtime = self._source_path.stat().st_mtime
        return abs(current_mtime - self._file_mtime) < 0.001  # 考虑浮点精度


@dataclass
class ValidationResult:
    """验证结果"""

    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def parse_frontmatter(content: str) -> tuple[dict[str, Any], str]:
    """解析 Markdown frontmatter"""
    pattern = r"^---\s*\n(.*?)\n---\s*\n(.*)$"
    match = re.match(pattern, content, re.DOTALL)

    if match:
        try:
            frontmatter = yaml.safe_load(match.group(1))
            body = match.group(2)
            return frontmatter or {}, body
        except yaml.YAMLError as e:
            logger.warning(f"YAML 解析错误: {e}")
            return {}, content

    return {}, content


class ToolRegistry:
    """工具注册表

    提供 Skill 的自动发现、注册、查询和验证功能。
    支持元数据缓存，避免重复解析。
    """

    def __init__(self, arsenal_path: Optional[str] = None):
        """初始化工具注册表

        Args:
            arsenal_path: 武器库根目录路径，默认使用 workspace/arsenal
        """
        self._skills: dict[str, SkillMetadata] = {}
        self._cache_metadata: dict[str, SkillMetadata] = {}

        # 设置武器库路径
        if arsenal_path:
            self._arsenal_path = Path(arsenal_path)
        else:
            # 默认路径：从当前文件向上找到 backend/workspace/arsenal
            current_file = Path(__file__).resolve()
            backend_dir = current_file.parent.parent
            self._arsenal_path = backend_dir / "workspace" / "arsenal"

        logger.info(f"ToolRegistry 初始化，武器库路径: {self._arsenal_path}")

    @property
    def arsenal_path(self) -> Path:
        """获取武器库路径"""
        return self._arsenal_path

    def auto_discover(self, arsenal_path: Optional[str] = None) -> int:
        """自动扫描并注册 arsenal 目录下的所有 Skill

        Args:
            arsenal_path: 可选的自定义武器库路径

        Returns:
            发现的 Skill 数量
        """
        search_path = Path(arsenal_path) if arsenal_path else self._arsenal_path

        if not search_path.exists():
            logger.warning(f"武器库目录不存在: {search_path}")
            return 0

        discovered = 0

        # 递归扫描所有 SKILL.md 文件
        for skill_file in search_path.rglob("SKILL.md"):
            if not skill_file.is_file():
                continue

            # 从路径推断类别 (arsenal/category/.../SKILL.md -> category)
            try:
                relative = skill_file.relative_to(search_path)
                category = relative.parts[0] if len(relative.parts) > 1 else "unknown"
            except ValueError:
                category = "unknown"

            try:
                if self._load_skill_from_file(skill_file, category):
                    discovered += 1
            except Exception as e:
                logger.warning(f"加载 Skill 失败 {skill_file}: {e}")

        logger.info(f"自动发现完成: 找到 {discovered} 个 Skill")
        return discovered

    def _load_skill_from_file(self, skill_file: Path, category: str) -> bool:
        """从文件加载 Skill

        Args:
            skill_file: SKILL.md 文件路径
            category: Skill 类别

        Returns:
            是否成功加载
        """
        content = skill_file.read_text(encoding="utf-8")
        frontmatter, _ = parse_frontmatter(content)

        if not frontmatter:
            logger.warning(f"Skill 文件缺少 frontmatter: {skill_file}")
            return False

        # 确保有 id
        if "id" not in frontmatter:
            # 使用目录名作为 id
            frontmatter["id"] = skill_file.parent.name

        # 确保有 category
        if "category" not in frontmatter:
            frontmatter["category"] = category

        # 创建元数据
        metadata = SkillMetadata.from_frontmatter(frontmatter, skill_file)

        # 注册
        self._skills[metadata.id] = metadata
        return True

    def register_skill(self, skill_path: str) -> bool:
        """手动注册单个 Skill

        Args:
            skill_path: Skill 目录路径或 SKILL.md 文件路径

        Returns:
            是否成功注册
        """
        path = Path(skill_path)

        # 如果是目录，查找 SKILL.md
        if path.is_dir():
            skill_file = path / "SKILL.md"
        else:
            skill_file = path

        if not skill_file.exists():
            logger.error(f"Skill 文件不存在: {skill_file}")
            return False

        try:
            # 推断类别（从父目录名）
            category = skill_file.parent.parent.name

            return self._load_skill_from_file(skill_file, category)
        except Exception as e:
            logger.error(f"注册 Skill 失败: {e}")
            return False

    def unregister(self, skill_id: str) -> bool:
        """注销 Skill

        Args:
            skill_id: Skill 唯一标识

        Returns:
            是否成功注销
        """
        if skill_id in self._skills:
            del self._skills[skill_id]
            # 同时清理缓存
            if skill_id in self._cache_metadata:
                del self._cache_metadata[skill_id]
            logger.debug(f"已注销 Skill: {skill_id}")
            return True
        return False

    def get_skill(self, skill_id: str) -> Optional[SkillMetadata]:
        """获取指定 Skill 的元数据

        Args:
            skill_id: Skill 唯一标识

        Returns:
            Skill 元数据，如果不存在返回 None
        """
        metadata = self._skills.get(skill_id)

        if metadata is None:
            return None

        # 检查缓存是否有效
        if not metadata.is_cache_valid():
            logger.debug(f"Skill 缓存过期，重新加载: {skill_id}")
            # 重新加载
            if metadata._source_path:
                try:
                    self._load_skill_from_file(
                        metadata._source_path,
                        metadata.category
                    )
                    metadata = self._skills.get(skill_id)
                except Exception as e:
                    logger.warning(f"刷新缓存失败 {skill_id}: {e}")

        return metadata

    def list_skills(self, category: Optional[str] = None) -> list[SkillMetadata]:
        """列出所有 Skill

        Args:
            category: 可选的类别过滤

        Returns:
            Skill 元数据列表
        """
        skills = list(self._skills.values())

        if category:
            skills = [s for s in skills if s.category == category]

        return skills

    def get_by_tag(self, tag: str) -> list[SkillMetadata]:
        """根据标签获取 Skill

        Args:
            tag: 标签名

        Returns:
            匹配的 Skill 列表
        """
        return [
            skill for skill in self._skills.values()
            if tag in skill.tags
        ]

    def search(self, query: str) -> list[SkillMetadata]:
        """搜索 Skill

        支持按名称、描述、标签、ID 搜索（不区分大小写）

        Args:
            query: 搜索关键词

        Returns:
            匹配的 Skill 列表
        """
        query_lower = query.lower()
        results = []

        for skill in self._skills.values():
            # 检查各个字段
            if query_lower in skill.name.lower():
                results.append(skill)
            elif query_lower in skill.description.lower():
                results.append(skill)
            elif query_lower in skill.id.lower():
                results.append(skill)
            elif any(query_lower in tag.lower() for tag in skill.tags):
                results.append(skill)

        return results

    def validate_skill(self, skill_id: str) -> ValidationResult:
        """验证 Skill 配置

        Args:
            skill_id: Skill 唯一标识

        Returns:
            验证结果
        """
        errors = []
        warnings = []

        metadata = self._skills.get(skill_id)
        if metadata is None:
            return ValidationResult(
                valid=False,
                errors=[f"Skill 不存在: {skill_id}"]
            )

        # 检查必需字段
        if not metadata.id:
            errors.append("缺少必需字段: id")

        if not metadata.name:
            errors.append("缺少必需字段: name")

        if not metadata.category:
            errors.append("缺少必需字段: category")
        elif metadata.category not in ("recon", "exploit", "post", "unknown"):
            warnings.append(f"未知的类别: {metadata.category}")

        if not metadata.version:
            warnings.append("缺少版本号，使用默认值 1.0.0")

        # 检查参数定义
        for param_name, param_def in metadata.parameters.items():
            if param_def.type not in ("string", "int", "bool", "array"):
                warnings.append(
                    f"参数 '{param_name}' 使用未知类型: {param_def.type}"
                )

        # 检查源文件
        if metadata._source_path:
            if not metadata._source_path.exists():
                errors.append(f"源文件不存在: {metadata._source_path}")
        else:
            warnings.append("缺少源文件路径信息")

        return ValidationResult(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings
        )

    def clear_cache(self) -> None:
        """清除所有缓存"""
        self._cache_metadata.clear()
        logger.info("工具注册表缓存已清除")

    def get_stats(self) -> dict[str, Any]:
        """获取注册表统计信息

        Returns:
            统计信息字典
        """
        categories = {}
        for skill in self._skills.values():
            categories[skill.category] = categories.get(skill.category, 0) + 1

        return {
            "total_skills": len(self._skills),
            "categories": categories,
            "arsenal_path": str(self._arsenal_path),
        }


# 全局注册表实例（单例模式）
_registry_instance: Optional[ToolRegistry] = None


def get_registry(arsenal_path: Optional[str] = None) -> ToolRegistry:
    """获取全局工具注册表实例

    Args:
        arsenal_path: 可选的武器库路径

    Returns:
        ToolRegistry 实例
    """
    global _registry_instance
    if _registry_instance is None:
        _registry_instance = ToolRegistry(arsenal_path)
    return _registry_instance


def reset_registry() -> None:
    """重置全局注册表（主要用于测试）"""
    global _registry_instance
    _registry_instance = None
