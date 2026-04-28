"""启动验证模块 - 检查环境配置和依赖项

在应用启动前执行以下检查：
1. 环境变量检查（LLM配置等）
2. Docker服务检查
3. 配置文件检查

所有错误提示使用中文，包含问题原因、解决步骤和配置文件路径。
"""
import os
import sys
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum


class CheckStatus(Enum):
    """检查状态"""
    PASS = "通过"
    WARNING = "警告"
    FAIL = "失败"


@dataclass
class CheckResult:
    """检查结果"""
    name: str
    status: CheckStatus
    message: str
    solution: str = ""
    details: Dict[str, Any] = field(default_factory=dict)


class StartupValidator:
    """启动验证器"""
    
    # 必需的环境变量
    REQUIRED_ENV_VARS = [
        ("OPENAI_API_KEY", "LLM API密钥，用于调用大语言模型"),
    ]
    
    # 可选但推荐的环境变量
    OPTIONAL_ENV_VARS = [
        ("OPENAI_BASE_URL", "LLM API基础URL，默认为 https://api.openai.com/v1"),
        ("LLM_MODEL", "LLM模型名称，默认为 qwen3.5-27b"),
    ]
    
    def __init__(self, base_dir: Optional[Path] = None):
        self.base_dir = base_dir or Path(__file__).parent.parent.resolve()
        self.results: List[CheckResult] = []
        self.has_errors = False
    
    def validate_all(self) -> bool:
        """执行所有验证检查
        
        Returns:
            bool: 是否所有检查都通过
        """
        print("\n" + "=" * 60)
        print("[检查] AutoPenTe 启动前环境检查")
        print("=" * 60)
        
        # 1. 检查环境变量
        self._check_env_vars()
        
        # 2. 检查 Docker
        self._check_docker()
        
        # 3. 检查工作目录
        self._check_workspace()
        
        # 4. 打印结果
        self._print_results()
        
        return not self.has_errors
    
    def _check_env_vars(self):
        """检查环境变量"""
        print("\n[检查] 环境变量...")
        
        # 检查必需变量
        for var_name, description in self.REQUIRED_ENV_VARS:
            value = os.getenv(var_name, "")
            if not value:
                # 检查是否有旧版变量名
                if var_name == "OPENAI_API_KEY" and os.getenv("LLM_API_KEY"):
                    self.results.append(CheckResult(
                        name=f"环境变量: {var_name}",
                        status=CheckStatus.WARNING,
                        message=f"检测到旧版变量名 LLM_API_KEY，建议使用 {var_name}",
                        solution=f"请将 LLM_API_KEY 重命名为 {var_name}"
                    ))
                    continue
                    
                self.results.append(CheckResult(
                    name=f"环境变量: {var_name}",
                    status=CheckStatus.FAIL,
                    message=f"缺少必需的环境变量: {var_name}\n    说明: {description}",
                    solution=f"请在 .env 文件中添加 {var_name}=your_api_key",
                    details={"file": str(self.base_dir / ".env")}
                ))
                self.has_errors = True
            else:
                # 隐藏密钥内容
                masked = value[:4] + "****" + value[-4:] if len(value) > 8 else "****"
                self.results.append(CheckResult(
                    name=f"环境变量: {var_name}",
                    status=CheckStatus.PASS,
                    message=f"已配置: {masked}",
                    details={"length": len(value)}
                ))
        
        # 检查可选变量
        for var_name, description in self.OPTIONAL_ENV_VARS:
            value = os.getenv(var_name, "")
            if not value:
                self.results.append(CheckResult(
                    name=f"环境变量: {var_name}",
                    status=CheckStatus.WARNING,
                    message=f"未配置，将使用默认值\n    说明: {description}",
                    solution=f"如需自定义，请在 .env 文件中添加 {var_name}=your_value"
                ))
            else:
                self.results.append(CheckResult(
                    name=f"环境变量: {var_name}",
                    status=CheckStatus.PASS,
                    message=f"已配置: {value[:50]}{'...' if len(value) > 50 else ''}"
                ))
    
    def _check_docker(self):
        """检查 Docker 服务"""
        print("\n[检查] Docker 服务...")
        
        # 检查 docker 命令是否存在
        docker_cmd = self._find_docker_cmd()
        if not docker_cmd:
            self.results.append(CheckResult(
                name="Docker 安装",
                status=CheckStatus.FAIL,
                message="未检测到 Docker 安装",
                solution="""请安装 Docker：
    1. Windows: 安装 Docker Desktop
       下载地址: https://www.docker.com/products/docker-desktop
    2. Linux: sudo apt-get install docker.io
    3. macOS: brew install --cask docker"""
            ))
            self.has_errors = True
            return
        
        # 检查 Docker 服务是否运行
        try:
            result = subprocess.run(
                [docker_cmd, "version"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                # 提取版本信息
                version_line = ""
                for line in result.stdout.split("\n"):
                    if "Version:" in line and "Server" in result.stdout[:result.stdout.find(line)]:
                        version_line = line.strip()
                        break
                
                self.results.append(CheckResult(
                    name="Docker 服务",
                    status=CheckStatus.PASS,
                    message=f"Docker 服务运行正常\n    {version_line}",
                    details={"command": docker_cmd}
                ))
            else:
                raise subprocess.CalledProcessError(result.returncode, docker_cmd)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError) as e:
            self.results.append(CheckResult(
                name="Docker 服务",
                status=CheckStatus.WARNING,
                message=f"Docker 服务未启动或无法连接，沙箱隔离功能将不可用",
                solution="""请启动 Docker 服务以启用沙箱隔离：
    1. Windows: 启动 Docker Desktop 应用
    2. Linux: sudo systemctl start docker
    3. macOS: 启动 Docker Desktop 应用
    
    启动后请等待 Docker 完全初始化（图标变绿）后再重试
    
    注意：Docker 未运行时，测试任务将直接在主机环境执行，请注意安全风险""",
                details={"error": str(e)}
            ))
    
    def _find_docker_cmd(self) -> Optional[str]:
        """查找 docker 命令路径"""
        for cmd in ["docker", "docker.exe"]:
            try:
                result = subprocess.run(
                    ["where" if sys.platform == "win32" else "which", cmd],
                    capture_output=True,
                    text=True
                )
                if result.returncode == 0:
                    return cmd
            except FileNotFoundError:
                continue
        return None
    
    def _check_workspace(self):
        """检查工作目录结构"""
        print("\n[检查] 工作目录...")
        
        required_dirs = [
            ("workspace/arsenal/exploit", "漏洞利用技能目录"),
            ("workspace/arsenal/recon", "侦察技能目录"),
            ("workspace/missions", "任务存储目录"),
        ]
        
        for dir_path, description in required_dirs:
            full_path = self.base_dir / dir_path
            if full_path.exists():
                self.results.append(CheckResult(
                    name=f"目录: {dir_path}",
                    status=CheckStatus.PASS,
                    message=f"存在: {full_path}"
                ))
            else:
                self.results.append(CheckResult(
                    name=f"目录: {dir_path}",
                    status=CheckStatus.WARNING,
                    message=f"目录不存在: {description}",
                    solution=f"创建目录: mkdir -p {full_path}"
                ))
        
        # 检查 .env 文件
        env_file = self.base_dir / ".env"
        env_example = self.base_dir / ".env.example"
        
        if env_file.exists():
            self.results.append(CheckResult(
                name="配置文件: .env",
                status=CheckStatus.PASS,
                message=f"已存在: {env_file}"
            ))
        else:
            if env_example.exists():
                self.results.append(CheckResult(
                    name="配置文件: .env",
                    status=CheckStatus.FAIL,
                    message="缺少 .env 配置文件",
                    solution=f"请复制示例文件并配置：\n    cp {env_example} {env_file}\n    然后编辑 {env_file} 填写你的 API 密钥"
                ))
            else:
                self.results.append(CheckResult(
                    name="配置文件: .env",
                    status=CheckStatus.FAIL,
                    message="缺少 .env 配置文件和示例文件",
                    solution=f"请创建 {env_file} 文件，包含以下必需变量：\n    OPENAI_API_KEY=your_api_key_here\n    OPENAI_BASE_URL=https://api.openai.com/v1"
                ))
            self.has_errors = True
    
    def _print_results(self):
        """打印检查结果"""
        print("\n" + "=" * 60)
        print("[检查结果]")
        print("=" * 60)
        
        # 分类统计
        pass_count = sum(1 for r in self.results if r.status == CheckStatus.PASS)
        warning_count = sum(1 for r in self.results if r.status == CheckStatus.WARNING)
        fail_count = sum(1 for r in self.results if r.status == CheckStatus.FAIL)
        
        # 打印失败项
        if fail_count > 0:
            print("\n" + "[失败] " * 10)
            print("以下问题需要解决后才能启动：")
            print("[失败] " * 10)
            for result in self.results:
                if result.status == CheckStatus.FAIL:
                    print(f"\n【{result.name}】")
                    print(f"  问题: {result.message}")
                    if result.solution:
                        print(f"  解决: {result.solution}")
                    if result.details.get("file"):
                        print(f"  文件: {result.details['file']}")
        
        # 打印警告项
        if warning_count > 0:
            print("\n" + "[警告] " * 10)
            print("警告（可以启动，但建议修复）：")
            print("[警告] " * 10)
            for result in self.results:
                if result.status == CheckStatus.WARNING:
                    print(f"\n【{result.name}】")
                    print(f"  说明: {result.message}")
                    if result.solution:
                        print(f"  建议: {result.solution}")
        
        # 打印统计
        print("\n" + "=" * 60)
        print(f"总计: {len(self.results)} 项检查")
        print(f"  [通过] {pass_count}")
        print(f"  [警告] {warning_count}")
        print(f"  [失败] {fail_count}")
        print("=" * 60)
        
        if self.has_errors:
            print("\n[X] 启动验证失败，请修复上述问题后重试")
        else:
            print("\n[OK] 启动验证通过")
    
    def get_health_status(self) -> Dict[str, Any]:
        """获取健康检查状态（用于API端点）"""
        return {
            "status": "healthy" if not self.has_errors else "unhealthy",
            "checks": [
                {
                    "name": r.name,
                    "status": r.status.value,
                    "message": r.message
                }
                for r in self.results
            ],
            "summary": {
                "total": len(self.results),
                "pass": sum(1 for r in self.results if r.status == CheckStatus.PASS),
                "warning": sum(1 for r in self.results if r.status == CheckStatus.WARNING),
                "fail": sum(1 for r in self.results if r.status == CheckStatus.FAIL),
            }
        }


def validate_startup(base_dir: Optional[Path] = None) -> bool:
    """快速验证启动环境
    
    Args:
        base_dir: 项目根目录
        
    Returns:
        bool: 是否通过验证
    """
    validator = StartupValidator(base_dir)
    return validator.validate_all()


if __name__ == "__main__":
    # 独立运行检查
    success = validate_startup()
    sys.exit(0 if success else 1)
