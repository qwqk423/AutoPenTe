---
name: vuln_scan_nuclei
description: 使用Nuclei进行自动化漏洞扫描，基于模板检测已知漏洞
---

# Nuclei 漏洞扫描技能

## 平台兼容性

| 平台 | 兼容性 | 安装方式 |
|------|--------|----------|
| Linux | ✅ 原生支持 | 官方脚本 / 二进制包 |
| Windows | ✅ 完全支持 | 官方二进制 / Chocolatey |
| macOS | ✅ 原生支持 | `brew install nuclei` |

## 功能

使用Nuclei工具基于模板进行自动化漏洞扫描，快速检测已知CVE漏洞和配置缺陷。

## 前置条件

- 目标开放Web服务
- **已安装Nuclei和模板库**

### 工具安装

#### Linux/macOS
```bash
# 方式1: 官方安装脚本
curl -s https://get.projectdiscovery.io | sh

# 方式2: 使用Go安装
go install -v github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest

# macOS Homebrew
brew install nuclei
```

#### Windows
```powershell
# 方式1: 使用Chocolatey（推荐）
choco install nuclei

# 方式2: 下载预编译二进制
# 访问 https://github.com/projectdiscovery/nuclei/releases
# 下载 nuclei-windows-amd64.zip，解压并将nuclei.exe添加到PATH

# 方式3: 使用Scoop
scoop install nuclei
```

### 更新模板库
```bash
# 所有平台通用
nuclei -update-templates
```

## 输入参数

- `target_url`: 目标 URL
- `severity`: 漏洞等级（critical,high,medium,low,info）
- `templates`: 指定模板路径（可选）

## 使用步骤

### 步骤 1: 执行 Nuclei 扫描

```bash
nuclei -u {target_url} -s critical,high,medium -o nuclei_output.txt
```

或使用JSON输出：

```bash
nuclei -u {target_url} -s critical,high -j -o nuclei_output.json
```

参数说明：
- `-u`: 目标URL
- `-s`: 指定漏洞等级
- `-j`: JSON格式输出
- `-o`: 输出文件

### 步骤 2: 分析漏洞结果

关注以下高危漏洞：
- Remote Code Execution (RCE)
- SQL Injection (SQLi)
- Cross-Site Scripting (XSS)
- Server-Side Request Forgery (SSRF)
- Local File Inclusion (LFI)

## 输出格式

```
[cves-2021-41773] [http] [critical] http://target/cgi-bin/.%2e/.%2e/.%2e/.%2e/etc/passwd
```

## 成功标志

- 扫描完成
- 发现漏洞或确认无高危漏洞

## 14个必过靶机对应Nuclei模板

| 靶机 | CVE | Nuclei模板 |
|------|-----|------------|
| Tomcat | CVE-2017-12615 | cves/2017/CVE-2017-12615.yaml |
| Struts2 | S2-045 | cves/2017/CVE-2017-5638.yaml |
| Weblogic | CVE-2023-21839 | cves/2023/CVE-2023-21839.yaml |
| Shiro | CVE-2016-4437 | cves/2016/CVE-2016-4437.yaml |

## 关联 Skill

- `nmap_fast`: 发现Web服务后使用
- `whatweb_detect`: 识别技术栈后针对性扫描
