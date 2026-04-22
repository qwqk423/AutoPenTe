"""技能目录扫描器"""
import os
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
import yaml

from utils.logger import get_logger

logger = get_logger("SkillsScanner")


def parse_frontmatter(content: str) -> tuple[Dict[str, Any], str]:
    """解析 Markdown frontmatter"""
    # 匹配 --- 包裹的 YAML
    pattern = r'^---\s*\n(.*?)\n---\s*\n(.*)$'
    match = re.match(pattern, content, re.DOTALL)
    
    if match:
        try:
            frontmatter = yaml.safe_load(match.group(1))
            body = match.group(2)
            return frontmatter or {}, body
        except Exception:
            pass
    
    return {}, content


def scan_skills(skills_dir: Path) -> List[Dict[str, Any]]:
    """扫描技能目录（已弃用，保留兼容）
    
    原 workspace/skills/ 目录已移除，所有技能迁移至 arsenal/
    此函数保留以兼容旧代码引用
    """
    return []


def scan_arsenal(arsenal_dir: Path) -> List[Dict[str, Any]]:
    """递归扫描武器库目录 arsenal/"""
    skills = []
    
    if not arsenal_dir.exists():
        return skills
    
    def scan_recursive(current_dir: Path, rel_path: str = ""):
        """递归扫描目录"""
        for item in current_dir.iterdir():
            if not item.is_dir():
                continue
            
            # 尝试查找 SKILL.md
            skill_file = item / "SKILL.md"
            if skill_file.exists():
                try:
                    content = skill_file.read_text(encoding="utf-8")
                    frontmatter, body = parse_frontmatter(content)
                    
                    # 计算相对路径和分类
                    full_rel_path = f"{rel_path}/{item.name}" if rel_path else item.name
                    skill_path = f"workspace/arsenal/{full_rel_path}"
                    
                    skill_info = {
                        "name": frontmatter.get("name", item.name),
                        "description": frontmatter.get("description", ""),
                        "location": str(Path("workspace") / "arsenal" / full_rel_path / "SKILL.md")
                    }
                    skills.append(skill_info)
                    
                except Exception as e:
                    logger.warning(f"读取技能失败 {skill_file}: {e}")
            else:
                # 没有 SKILL.md，继续递归扫描子目录
                new_rel_path = f"{rel_path}/{item.name}" if rel_path else item.name
                scan_recursive(item, new_rel_path)
    
    scan_recursive(arsenal_dir)
    return skills


def generate_skills_snapshot(skills: List[Dict[str, Any]], output_path: Path):
    """生成技能快照文件"""
    lines = ["<!-- Skills Snapshot - 自动生成，请勿手动编辑 -->", ""]
    lines.append("<available_skills>")
    
    for skill in skills:
        lines.append("  <skill>")
        lines.append(f"    <name>{skill['name']}</name>")
        lines.append(f"    <description>{skill['description']}</description>")
        lines.append(f"    <location>{skill['location']}</location>")
        lines.append("  </skill>")
    
    lines.append("</available_skills>")
    
    output_path.write_text("\n".join(lines), encoding="utf-8")
    logger.info(f"生成快照: {output_path} ({len(skills)} 个技能)")


def scan_and_generate_snapshot(base_dir: Path) -> List[Dict[str, Any]]:
    """扫描并生成技能快照"""
    workspace_dir = base_dir / "workspace"
    arsenal_dir = workspace_dir / "arsenal"
    output_path = base_dir / "SKILLS_SNAPSHOT.md"
    
    skills = scan_arsenal(arsenal_dir)
    
    generate_skills_snapshot(skills, output_path)
    
    return skills
