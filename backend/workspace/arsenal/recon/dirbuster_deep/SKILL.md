---
name: dirbuster_deep
description: 使用DirBuster进行深度目录扫描，使用大字典发现隐藏路径
---

# DirBuster 深度目录扫描技能

## 平台兼容性

| 平台 | 支持状态 | 说明 |
|------|----------|------|
| Linux | ✅ 完全支持 | 原生工具可用 |
| Windows | ✅ 支持 | 需安装Go环境或使用WSL |
| macOS | ✅ 支持 | 原生工具可用 |

## 功能

使用DirBuster或大字典进行深度目录扫描，发现更多隐藏路径和敏感文件。

## 前置条件

- 目标开放Web端口
- 有足够的扫描时间
- 已安装字典文件

## 路径对照表

| 类型 | Linux 路径 | Windows 路径 |
|------|------------|--------------|
| Dirb 字典 | `/usr/share/wordlists/dirb/common.txt` | `C:\SecLists\Discovery\Web-Content\common.txt` |
| SecLists 字典 | `/usr/share/wordlists/seclists/` | `C:\SecLists\` |
| Dirbuster 字典 | `/usr/share/wordlists/dirbuster/directory-list-2.3-medium.txt` | `C:\SecLists\Discovery\Web-Content\directory-list-2.3-medium.txt` |
| 自定义字典 | `/opt/wordlists/` | `C:\Wordlists\` |

## 工具安装

### Linux

```bash
# Kali/Ubuntu/Debian
sudo apt-get install gobuster feroxbuster

# 字典文件
sudo apt-get install wordlists seclists
```

### Windows

```powershell
# 安装 Go (gobuster需要)
# 下载: https://golang.org/dl/
# 或使用 Chocolatey
choco install golang

# 安装 gobuster
go install github.com/OJ/gobuster/v3@latest

# 安装 feroxbuster (需配置好环境变量)
# 下载预编译版本: https://github.com/epi052/feroxbuster/releases

# 下载字典文件
# 下载 SecLists: https://github.com/danielmiessler/SecLists
# 解压到 C:\SecLists\
```

### macOS

```bash
brew install gobuster feroxbuster
brew install seclists
```

## 输入参数

- `target_url`: 目标 URL
- `wordlist`: 大字典文件路径
- `file_extensions`: 文件扩展名列表

## 使用步骤

#### Linux

### 步骤 1: 执行深度扫描

使用 gobuster（DirBuster的现代替代品）：

```bash
gobuster dir -u {target_url} -w /usr/share/wordlists/dirb/common.txt -x php,asp,jsp,html,txt,bak -t 50 -o gobuster_output.txt
```

或使用 feroxbuster：

```bash
feroxbuster -u {target_url} -w /usr/share/wordlists/dirbuster/directory-list-2.3-medium.txt -x php,asp,jsp -t 50
```

#### Windows

### 步骤 1: 执行深度扫描

使用 gobuster：

```powershell
gobuster dir -u {target_url} -w C:\SecLists\Discovery\Web-Content\common.txt -x php,asp,jsp,html,txt,bak -t 50 -o gobuster_output.txt
```

或使用 feroxbuster：

```powershell
feroxbuster -u {target_url} -w C:\SecLists\Discovery\Web-Content\directory-list-2.3-medium.txt -x php,asp,jsp -t 50
```

使用 PowerShell 替代方案（无第三方工具时）：

```powershell
# 基础目录扫描脚本
$target = "{target_url}"
$wordlist = Get-Content "C:\SecLists\Discovery\Web-Content\common.txt"
$extensions = @(".php", ".asp", ".jsp", ".html", ".txt", ".bak")

foreach ($path in $wordlist) {
    $url = "$target/$path"
    try {
        $response = Invoke-WebRequest -Uri $url -Method HEAD -TimeoutSec 5 -ErrorAction SilentlyContinue
        if ($response.StatusCode -eq 200 -or $response.StatusCode -eq 301) {
            Write-Host "[+] Found: $url ($($response.StatusCode))" -ForegroundColor Green
        }
    } catch {}
    
    # 测试文件扩展名
    foreach ($ext in $extensions) {
        $fileUrl = "$url$ext"
        try {
            $response = Invoke-WebRequest -Uri $fileUrl -Method HEAD -TimeoutSec 3 -ErrorAction SilentlyContinue
            if ($response.StatusCode -eq 200) {
                Write-Host "[+] Found: $fileUrl" -ForegroundColor Green
            }
        } catch {}
    }
}
```

### 步骤 2: 分析结果

深度扫描可能发现：
- 隐藏的管理接口
- 备份文件和源码泄露
- 测试页面和调试接口
- API端点

## 输出格式

文本格式，包含发现的URL和状态码。

## 成功标志

- 扫描完成
- 发现比快速扫描更多的隐藏路径

## 与 dirsearch_fast 的区别

| 特性 | dirsearch_fast | dirbuster_deep |
|------|----------------|----------------|
| 字典大小 | 小字典(~1000) | 大字典(~20000+) |
| 扫描时间 | 快(1-3分钟) | 慢(10-30分钟) |
| 发现率 | 基础路径 | 隐藏路径 |
| 使用场景 | 初筛 | 深度挖掘 |

## 关联 Skill

- `dirsearch_fast`: 快速初筛
- `ffuf_fuzz`: 需要FUZZ参数时使用
