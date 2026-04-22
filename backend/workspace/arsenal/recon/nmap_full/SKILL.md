---
name: nmap_full
description: 对目标IP进行全端口扫描(1-65535)，发现所有开放端口和服务
---

# nmap 全端口扫描技能

## 平台兼容性

| 平台 | 兼容性 | 安装方式 |
|------|--------|----------|
| Linux | ✅ 原生支持 | `apt install nmap` / `yum install nmap` |
| Windows | ✅ 完全支持 | Chocolatey / 官方安装包 |
| macOS | ✅ 原生支持 | `brew install nmap` |

## 功能

对目标主机进行全端口扫描(1-65535)，发现所有开放端口、运行服务和版本信息。

## 前置条件

- 目标IP可达（网络连通）
- 扫描权限（本地测试环境）
- 扫描时间充足（全端口扫描较慢）
- **已安装nmap工具**

### 工具安装

#### Linux/macOS
```bash
# Ubuntu/Debian
sudo apt install nmap

# CentOS/RHEL
sudo yum install nmap

# macOS
brew install nmap
```

#### Windows
```powershell
# 方式1: 使用Chocolatey（推荐）
choco install nmap

# 方式2: 官方安装包
# 访问 https://nmap.org/download.html 下载Windows安装程序
# 安装后确保nmap.exe在系统PATH中
```

## 输入参数

- `target_ip`: 目标 IP 地址
- `timing`: 扫描速度模板（默认 T4）

## 使用步骤

### 步骤 1: 执行 nmap 全端口扫描

```bash
nmap -sV -p- -T4 --version-intensity 5 -oX - {target_ip}
```

参数说明：
- `-sV`: 检测服务版本
- `-p-`: 扫描全部65535个端口
- `-T4`: 扫描速度模板
- `--version-intensity 5`: 版本检测级别
- `-oX -`: 输出XML格式

### 步骤 2: 解析扫描结果

提取开放端口、服务名称和版本信息。

## 输出格式

XML格式输出，包含所有开放端口详情。

## 成功标志

- 扫描完成（可能耗时较长）
- 返回所有开放端口列表

## 注意事项

1. **扫描时间**: 全端口扫描可能需要10-30分钟
2. **网络负载**: 大量连接可能被防火墙拦截
3. **建议使用场景**: nmap_fast未发现有价值端口时使用
4. **Windows环境**: 使用nmap时需以管理员身份运行CMD或PowerShell以获得完整功能

## 关联 Skill

- `nmap_fast`: 快速扫描TOP 1000端口
