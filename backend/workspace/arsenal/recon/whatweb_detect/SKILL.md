---
name: whatweb_detect
description: 使用WhatWeb进行Web技术指纹识别
---

# WhatWeb 指纹识别技能

## 平台兼容性

| 平台 | 兼容性 | 安装方式 |
|------|--------|----------|
| Linux | ✅ 原生支持 | `apt install whatweb` |
| Windows | ⚠️ 需WSL | WSL / Ruby手动安装 |
| macOS | ✅ 原生支持 | `brew install whatweb` |

## 功能

使用WhatWeb工具识别Web应用的技术栈，包括CMS、框架、中间件、JavaScript库等。

## 前置条件

- 目标开放Web端口（80/443/8080等）
- 网络可访问目标URL
- **已安装WhatWeb**

### 工具安装

#### Linux
```bash
# Ubuntu/Debian
sudo apt install whatweb

# CentOS/RHEL（需先安装Ruby）
sudo yum install ruby ruby-devel
wget https://github.com/urbanadventurer/WhatWeb/archive/refs/tags/v0.5.5.tar.gz
tar -xzf v0.5.5.tar.gz
cd WhatWeb-0.5.5
sudo make install
```

#### Windows
```powershell
# 方式1: 使用WSL（推荐）
# 在WSL中按Linux方式安装

# 方式2: Ruby手动安装
# 1. 安装Ruby: choco install ruby
# 2. 克隆仓库: git clone https://github.com/urbanadventurer/WhatWeb.git
# 3. 运行: ruby whatweb.rb http://target
```

#### macOS
```bash
brew install whatweb
```

## 输入参数

- `target_url`: 目标 URL（如 http://172.18.0.2:8080）

## 使用步骤

### 步骤 1: 执行 WhatWeb 扫描

```bash
whatweb -a 3 --colour=never {target_url}
```

参数说明：
- `-a 3`: 攻击级别（1-4，3为详细）
- `--colour=never`: 禁用颜色输出

### 步骤 2: 解析识别结果

识别结果包含：
- Web服务器类型（Apache/Nginx/IIS）
- 中间件版本（Tomcat/JBoss/Weblogic）
- CMS类型（WordPress/Joomla/Drupal）
- 前端框架（React/Vue/Angular）
- JavaScript库（jQuery/Bootstrap）

## 输出格式

文本格式，每行一个识别结果：
```
http://172.18.0.2:8080 [200 OK] Apache[2.4], Tomcat[7.0], JQuery[1.8]
```

## 成功标志

- 成功获取HTTP响应
- 识别出至少一项技术特征

## 关键识别规则

| 识别特征 | 可能漏洞 |
|----------|----------|
| Tomcat 7.x | CVE-2017-12615 PUT RCE |
| Struts2 | S2-045 / S2-057 RCE |
| Weblogic | CVE-2023-21839 反序列化 |
| Shiro | CVE-2016-4437 RememberMe |
| ThinkPHP | 5.0.23-rce |
| Django | CVE-2022-34265 |
| Flask | SSTI 模板注入 |

## 关联 Skill

- `nmap_fast`: 发现Web端口后使用
- `wappalyzer_cli`: 更详细的技术栈识别
