"""文件操作 API"""
from pathlib import Path
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from graph.agent import agent_manager
from utils.logger import get_logger
from utils.security import is_path_allowed

logger = get_logger("FilesAPI")

router = APIRouter()


class SaveFileRequest(BaseModel):
    """保存文件请求"""
    path: str
    content: str


# 允许的文件路径前缀
ALLOWED_PREFIXES = ["workspace/", "knowledge/"]
ALLOWED_ROOT_FILES = ["SKILLS_SNAPSHOT.md"]


@router.get("/files")
async def read_file(path: str = Query(..., description="文件路径")):
    """读取文件内容或列出目录"""
    logger.debug(f"读取文件请求: {path}")
    
    allowed, msg = is_path_allowed(path, ALLOWED_PREFIXES, ALLOWED_ROOT_FILES)
    if not allowed:
        raise HTTPException(status_code=403, detail=msg)
    
    base_dir = agent_manager.base_dir
    file_path = base_dir / path
    
    # 确保文件在 base_dir 内
    try:
        file_path.resolve().relative_to(base_dir.resolve())
    except ValueError:
        logger.warning(f"路径逃逸检测: {path}")
        raise HTTPException(status_code=403, detail="路径逃逸检测")
    
    if not file_path.exists():
        logger.debug(f"文件不存在: {path}")
        raise HTTPException(status_code=404, detail="File not found")
    
    # 如果是目录，返回目录列表
    if file_path.is_dir():
        try:
            files = []
            for item in file_path.iterdir():
                files.append({
                    "name": item.name,
                    "is_dir": item.is_dir()
                })
            # 排序：目录在前，文件在后，按名称排序
            files.sort(key=lambda x: (not x["is_dir"], x["name"]))
            logger.debug(f"目录列表: {path}, 共 {len(files)} 项")
            return {"path": path, "files": files}
        except PermissionError as e:
            logger.error(f"读取目录权限不足 [{path}]: {e}")
            raise HTTPException(status_code=403, detail=f"读取目录权限不足: {str(e)}")
        except Exception as e:
            logger.error(f"读取目录失败 [{path}]: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to list directory: {str(e)}")
    
    # 读取文件内容
    try:
        content = file_path.read_text(encoding="utf-8")
        logger.debug(f"文件读取成功: {path}, 大小={len(content)}字符")
        return {"path": path, "content": content}
    except UnicodeDecodeError as e:
        logger.error(f"文件编码错误 [{path}]: {e}")
        raise HTTPException(status_code=500, detail=f"文件编码错误，无法读取为文本: {str(e)}")
    except PermissionError as e:
        logger.error(f"文件读取权限不足 [{path}]: {e}")
        raise HTTPException(status_code=403, detail=f"读取文件权限不足: {str(e)}")
    except Exception as e:
        logger.error(f"读取文件失败 [{path}]: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to read file: {str(e)}")


@router.post("/files")
async def save_file(request: SaveFileRequest):
    """保存文件"""
    logger.debug(f"保存文件请求: {request.path}, 内容长度={len(request.content)}")
    
    allowed, msg = is_path_allowed(request.path, ALLOWED_PREFIXES, ALLOWED_ROOT_FILES)
    if not allowed:
        raise HTTPException(status_code=403, detail=msg)
    
    base_dir = agent_manager.base_dir
    file_path = base_dir / request.path
    
    # 确保文件在 base_dir 内
    try:
        file_path.resolve().relative_to(base_dir.resolve())
    except ValueError:
        logger.warning(f"路径逃逸检测: {request.path}")
        raise HTTPException(status_code=403, detail="路径逃逸检测")
    
    # 确保目录存在
    try:
        file_path.parent.mkdir(parents=True, exist_ok=True)
    except PermissionError as e:
        logger.error(f"创建目录权限不足 [{file_path.parent}]: {e}")
        raise HTTPException(status_code=403, detail=f"创建目录权限不足: {str(e)}")
    except Exception as e:
        logger.error(f"创建目录失败 [{file_path.parent}]: {e}")
        raise HTTPException(status_code=500, detail=f"创建目录失败: {str(e)}")
    
    try:
        file_path.write_text(request.content, encoding="utf-8")
        logger.info(f"文件保存成功: {request.path}, 大小={len(request.content)}字符")
        
        # 注：RAG/记忆索引功能已禁用（渗透测试平台不需要）
        # if request.path.startswith("workspace/memory/") and request.path.endswith(".md"):
        #     import re
        #     if re.match(r'^workspace/memory/\d{4}-\d{2}-\d{2}\.md$', request.path):
        #         try:
        #             indexer = get_memory_indexer(base_dir)
        #             indexer.rebuild_index()
        #             logger.info(f"{request.path} 已更新，记忆索引重建完成")
        #         except Exception as e:
        #             logger.error(f"重建记忆索引失败: {e}")
        
        return {"path": request.path, "success": True}
    except PermissionError as e:
        logger.error(f"写入文件权限不足 [{request.path}]: {e}")
        raise HTTPException(status_code=403, detail=f"写入文件权限不足: {str(e)}")
    except Exception as e:
        logger.error(f"保存文件失败 [{request.path}]: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")


@router.get("/skills")
async def list_skills():
    """列出所有可用技能"""
    logger.debug("列出所有技能")

    try:
        from tools.skills_scanner import scan_skills, scan_arsenal
    except ImportError as e:
        logger.error(f"导入 skills_scanner 失败: {e}")
        raise HTTPException(status_code=500, detail="技能扫描模块加载失败")

    base_dir = agent_manager.base_dir
    workspace_dir = base_dir / "workspace"
    skills_dir = workspace_dir / "skills"
    arsenal_dir = workspace_dir / "arsenal"

    try:
        skills = []
        skills.extend(scan_skills(skills_dir))
        skills.extend(scan_arsenal(arsenal_dir))
        logger.info(f"扫描到 {len(skills)} 个技能")
        return {"skills": skills}
    except FileNotFoundError:
        logger.warning(f"技能目录不存在")
        return {"skills": []}
    except Exception as e:
        logger.error(f"扫描技能失败: {e}")
        raise HTTPException(status_code=500, detail=f"扫描技能失败: {str(e)}")
