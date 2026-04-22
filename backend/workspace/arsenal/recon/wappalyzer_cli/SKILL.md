---
name: wappalyzer_cli
description: 使用Wappalyzer进行深度技术栈识别
---

# Wappalyzer 深度识别技能

## 平台兼容性

| 平台 | 兼容性 | 安装方式 |
|------|--------|----------|
| Linux | ✅ 完全支持 | npm全局安装 |
| Windows | ✅ 完全支持 | npm全局安装 |
| macOS | ✅ 完全支持 | npm全局安装 |

## 功能

使用Wappalyzer CLI工具深度识别Web应用的技术栈，识别准确率高于WhatWeb。

## 前置条件

- 目标开放Web端口
- **已安装Node.js和Wappalyzer CLI**

### 工具安装

#### 安装Node.js

**Linux/macOS:**
```bash
# Ubuntu/Debian
curl -fsSL https://deb.nodesource.com/setup_lts.x | sudo -E bash -
sudo apt install -y nodejs

# CentOS/RHEL
curl -fsSL https://rpm.nodesource.com/setup_lts.x | sudo bash -
sudo yum install -y nodejs

# macOS
brew install node
```

**Windows:**
```powershell
# 方式1: 使用Chocolatey（推荐）
choco install nodejs

# 方式2: 官方安装包
# 访问 https://nodejs.org/ 下载LTS版本安装程序
```

#### 安装Wappalyzer
```bash
# 所有平台通用
npm install -g wappalyzer
```

## 输入参数

- `target_url`: 目标 URL

## 使用步骤

### 步骤 1: 执行 Wappalyzer 扫描

```bash
wappalyzer {target_url} -o json
```

参数说明：
- `-o json`: 输出JSON格式

### 步骤 2: 解析技术栈信息

JSON格式包含详细的技术识别结果：
- 服务器软件
- 编程语言
- 数据库
- 前端框架
- 分析工具
- CDN等

## 输出格式

```json
{
  "urls": ["http://172.18.0.2:8080"],
  "technologies": [
    {"name": "Apache Tomcat", "confidence": 100, "version": "7.0.79"},
    {"name": "Java", "confidence": 100}
  ]
}
```

## 成功标志

- 成功获取页面内容
- 返回技术栈识别结果

## 关联 Skill

- `whatweb_detect`: 快速识别初筛
- `nmap_fast`: 确认Web服务存在
