---
name: masscan_quick
description: 使用Masscan进行超快速异步端口扫描
---

# Masscan 超快速扫描技能

## 平台兼容性

| 平台 | 兼容性 | 安装方式 |
|------|--------|----------|
| Linux | ✅ 原生支持 | 源码编译安装 |
| Windows | ⚠️ 需手动构建 | 源码编译 / WSL |
| macOS | ✅ 原生支持 | `brew install masscan` |

## 功能

使用Masscan进行超高速异步端口扫描，适用于大范围网络资产发现。

## 前置条件

- 目标IP可达
- 系统支持Masscan（需要root权限）
- **已安装masscan工具**

### 工具安装

#### Linux (源码编译)
```bash
# 安装依赖
sudo apt install git gcc make libpcap-dev

# 克隆并编译
git clone https://github.com/robertdavidgraham/masscan.git
cd masscan
make
sudo make install
```

#### Windows
```powershell
# 方式1: 使用WSL（推荐）
# 在WSL Ubuntu中按Linux方式安装

# 方式2: 源码编译（需要Visual Studio）
# 参考官方文档: https://github.com/robertdavidgraham/masscan
# 注意: Windows下需要安装WinPcap或Npcap库

# 方式3: 使用预编译二进制（第三方）
# 从GitHub Release下载或使用choco
choco install masscan
```

#### macOS
```bash
brew install masscan
```

## 输入参数

- `target_ip`: 目标 IP 地址或CIDR网段
- `ports`: 端口范围（默认 1-65535 或指定范围）
- `rate`: 发包速率（默认 1000）

## 使用步骤

### 步骤 1: 执行 Masscan 扫描

```bash
masscan {target_ip} -p1-65535 --rate=1000 -oJ -
```

参数说明：
- `-p1-65535`: 扫描端口范围
- `--rate=1000`: 每秒发包数
- `-oJ -`: 输出JSON格式到标准输出

### 步骤 2: 结果分析

JSON格式包含端口、协议和状态信息。

## 输出格式

```json
[
  {"ip": "172.18.0.2", "ports": [{"port": 8080, "proto": "tcp", "status": "open"}]}
]
```

## 成功标志

- 扫描命令执行成功
- 返回开放端口列表

## 注意事项

1. **权限要求**: Masscan需要root权限运行（Linux/macOS）
2. **网络影响**: 高速扫描可能产生大量网络流量
3. **准确性**: 异步扫描可能有一定误报率，建议结合nmap验证
4. **Windows限制**: Windows下masscan功能受限，建议使用WSL环境

## 关联 Skill

- `nmap_fast`: 用于验证Masscan发现的开放端口
