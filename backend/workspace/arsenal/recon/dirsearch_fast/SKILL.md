---
name: dirsearch_fast
description: 使用Dirsearch进行快速目录和文件爆破
---

# Dirsearch 快速目录爆破技能

## 平台兼容性

| 平台 | 兼容性 | 安装方式 |
|------|--------|----------|
| Linux | ✅ 原生支持 | pip / 源码安装 |
| Windows | ✅ 完全支持 | pip / 源码安装 |
| macOS | ✅ 原生支持 | pip / 源码安装 |

## 功能

使用Dirsearch工具快速爆破Web目录和敏感文件，发现隐藏接口和管理后台。

## 前置条件

- 目标开放Web端口
- 网络可访问目标URL
- **已安装Python 3和Dirsearch**

### 工具安装

#### 安装Python 3

**Linux/macOS:**
```bash
# Ubuntu/Debian
sudo apt install python3 python3-pip

# CentOS/RHEL
sudo yum install python3 python3-pip

# macOS (通常已预装)
brew install python3
```

**Windows:**
```powershell
# 方式1: 使用Chocolatey
choco install python

# 方式2: 官方安装包
# 访问 https://www.python.org/downloads/windows/ 下载安装
# 安装时勾选"Add Python to PATH"
```

#### 安装Dirsearch
```bash
# 所有平台通用
pip3 install dirsearch

# 或使用源码
pip3 install git+https://github.com/maurosoria/dirsearch.git
```

## 输入参数

- `target_url`: 目标 URL
- `wordlist`: 字典文件（默认使用小字典）
- `extensions`: 扩展名（如 php,asp,jsp,html）

## 使用步骤

### 步骤 1: 执行 Dirsearch 扫描

```bash
dirsearch -u {target_url} -e php,asp,jsp,html,txt -t 20 --format=json -o -
```

参数说明：
- `-u`: 目标URL
- `-e`: 扫描的扩展名
- `-t 20`: 20线程并发
- `--format=json -o -`: 输出JSON到stdout

### 步骤 2: 分析扫描结果

关注以下状态码的响应：
- `200`: 存在的页面
- `301/302`: 重定向页面
- `401/403`: 需要认证或禁止访问（可能存在敏感页面）

## 输出格式

JSON格式包含发现的URL列表和状态码。

## 成功标志

- 扫描完成
- 发现有效目录或文件

## 敏感路径清单

| 路径 | 说明 | 风险 |
|------|------|------|
| /admin | 管理后台 | 弱口令/未授权 |
| /manager/html | Tomcat管理 | 弱口令 |
| /actuator | Spring Boot端点 | 信息泄露 |
| /.git/ | Git仓库 | 源码泄露 |
| /config.php.bak | 备份文件 | 配置泄露 |
| /phpinfo.php | PHP信息 | 系统信息泄露 |

## 关联 Skill

- `nmap_fast`: 确认Web服务后使用
- `dirbuster_deep`: 需要深度扫描时使用
