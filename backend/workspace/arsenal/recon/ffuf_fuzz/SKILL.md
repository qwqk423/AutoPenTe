---
name: ffuf_fuzz
description: 使用FFUF进行高速FUZZ测试，发现参数和路径
---

# FFUF 高速FUZZ技能

## 平台兼容性

| 平台 | 支持状态 | 说明 |
|------|----------|------|
| Linux | ✅ 完全支持 | 原生工具可用 |
| Windows | ✅ 支持 | 预编译二进制可用 |
| macOS | ✅ 支持 | 原生工具可用 |

## 功能

使用FFUF工具进行高速FUZZ测试，发现URL参数、虚拟主机、子域名等。

## 前置条件

- 目标开放Web服务
- 网络可访问
- 已安装FFUF和字典文件

## 路径对照表

| 类型 | Linux 路径 | Windows 路径 |
|------|------------|--------------|
| SecLists 目录 | `/usr/share/wordlists/seclists/` | `C:\SecLists\` |
| Dirb 字典 | `/usr/share/wordlists/dirb/common.txt` | `C:\SecLists\Discovery\Web-Content\common.txt` |
| Burp 参数字典 | `/usr/share/wordlists/seclists/Discovery/Web-Content/burp-parameter-names.txt` | `C:\SecLists\Discovery\Web-Content\burp-parameter-names.txt` |
| 子域名字典 | `/usr/share/wordlists/seclists/Discovery/DNS/subdomains-top1million-5000.txt` | `C:\SecLists\Discovery\DNS\subdomains-top1million-5000.txt` |

## 工具安装

### Linux

```bash
# 方法1: 从GitHub下载
wget https://github.com/ffuf/ffuf/releases/download/v2.1.0/ffuf_2.1.0_linux_amd64.tar.gz
tar -xzf ffuf_2.1.0_linux_amd64.tar.gz
sudo mv ffuf /usr/local/bin/

# 方法2: 从源码编译
go install github.com/ffuf/ffuf/v2@latest

# 安装字典
sudo apt-get install seclists
```

### Windows

```powershell
# 下载预编译二进制
# 1. 访问: https://github.com/ffuf/ffuf/releases
# 2. 下载 ffuf_2.1.0_windows_amd64.zip
# 3. 解压并将 ffuf.exe 添加到 PATH

# PowerShell 下载示例
Invoke-WebRequest -Uri "https://github.com/ffuf/ffuf/releases/download/v2.1.0/ffuf_2.1.0_windows_amd64.zip" -OutFile "ffuf.zip"
Expand-Archive -Path "ffuf.zip" -DestinationPath "C:\Tools\ffuf"
# 将 C:\Tools\ffuf 添加到系统 PATH

# 下载字典文件
# 下载 SecLists: https://github.com/danielmiessler/SecLists/archive/refs/heads/master.zip
# 解压到 C:\SecLists\
```

### macOS

```bash
brew install ffuf
brew install seclists
```

## 输入参数

- `target_url`: 目标 URL（含FUZZ关键字）
- `wordlist`: 字典文件
- `fuzz_mode`: FUZZ模式（path/param/vhost等）

## 使用步骤

#### Linux

### 步骤 1: 路径FUZZ

```bash
ffuf -u {target_url}/FUZZ -w /usr/share/wordlists/dirb/common.txt -mc 200,301,302 -t 100 -o ffuf_output.json
```

### 步骤 2: 参数FUZZ（GET）

```bash
ffuf -u "{target_url}/page?FUZZ=test" -w /usr/share/wordlists/seclists/Discovery/Web-Content/burp-parameter-names.txt -mc 200
```

### 步骤 3: 虚拟主机FUZZ

```bash
ffuf -u {target_url} -H "Host: FUZZ.example.com" -w /usr/share/wordlists/seclists/Discovery/DNS/subdomains-top1million-5000.txt
```

#### Windows

### 步骤 1: 路径FUZZ

```powershell
ffuf.exe -u {target_url}/FUZZ -w C:\SecLists\Discovery\Web-Content\common.txt -mc 200,301,302 -t 100 -o ffuf_output.json
```

### 步骤 2: 参数FUZZ（GET）

```powershell
ffuf.exe -u "{target_url}/page?FUZZ=test" -w C:\SecLists\Discovery\Web-Content\burp-parameter-names.txt -mc 200
```

### 步骤 3: 虚拟主机FUZZ

```powershell
ffuf.exe -u {target_url} -H "Host: FUZZ.example.com" -w C:\SecLists\Discovery\DNS\subdomains-top1million-5000.txt
```

### 步骤 4: PowerShell 替代方案

如果无法使用FFUF，可使用PowerShell实现基础FUZZ功能：

```powershell
# 路径FUZZ
$target = "{target_url}/PLACEHOLDER"
$wordlist = Get-Content "C:\SecLists\Discovery\Web-Content\common.txt"

foreach ($word in $wordlist) {
    $url = $target.Replace("PLACEHOLDER", $word)
    try {
        $response = Invoke-WebRequest -Uri $url -Method GET -TimeoutSec 5 -ErrorAction SilentlyContinue
        if ($response.StatusCode -in @(200, 301, 302)) {
            Write-Host "[+] Found: $url ($($response.StatusCode))" -ForegroundColor Green
        }
    } catch {
        if ($_.Exception.Response.StatusCode -in @(200, 301, 302)) {
            Write-Host "[+] Found: $url" -ForegroundColor Green
        }
    }
}
```

参数说明：
- `-u`: 目标URL，FUZZ为替换点
- `-w`: 字典文件
- `-mc`: 匹配的状态码
- `-t`: 线程数
- `-o`: 输出文件

## 输出格式

JSON格式包含所有匹配结果。

## 成功标志

- 发现有效路径/参数/主机

## 关联 Skill

- `dirsearch_fast`: 目录扫描替代方案
- `dirbuster_deep`: 需要深度扫描时
