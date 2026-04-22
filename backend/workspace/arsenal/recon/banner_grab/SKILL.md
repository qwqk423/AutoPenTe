---
name: banner_grab
description: 获取目标服务的Banner信息，识别服务版本
---

# Banner 抓取技能

## 平台兼容性

| 平台 | 支持状态 | 说明 |
|------|----------|------|
| Linux | ✅ 完全支持 | nc/nmap原生可用 |
| Windows | ✅ 支持 | ncat/nmap/PowerShell可用 |
| macOS | ✅ 支持 | nc/nmap可用 |

## 功能

通过连接目标端口获取服务Banner信息，用于识别服务类型和版本。

## 前置条件

- 目标端口开放
- 服务返回Banner信息

## 工具安装

### Linux

```bash
# netcat 通常预装
# 安装 nmap
sudo apt-get install nmap netcat
```

### Windows

```powershell
# 方案1: 使用 Nmap (推荐)
# 下载: https://nmap.org/download.html
# Nmap 包含 ncat.exe

# 方案2: 使用 Netcat for Windows
# 下载: https://nmap.org/ncat/
# 或使用: https://eternallybored.org/misc/netcat/

# 方案3: 使用 PowerShell (无需安装)
# 内置功能

# Chocolatey 安装
choco install nmap
```

### macOS

```bash
brew install netcat nmap
```

## 输入参数

- `target_ip`: 目标 IP 地址
- `port`: 目标端口

## 使用步骤

#### Linux

### 步骤 1: 使用 netcat 抓取 Banner

```bash
echo "" | nc -v -w 2 {target_ip} {port} 2>&1
```

或使用 nmap 脚本：

```bash
nmap -sV --script=banner -p {port} {target_ip}
```

#### Windows

### 步骤 1: 使用 ncat 抓取 Banner

```powershell
# 如果安装了 Nmap/ncat
echo "" | ncat -v -w 2 {target_ip} {port} 2>&1
```

### 步骤 2: 使用 PowerShell 抓取 Banner

```powershell
# 基础 TCP Banner 抓取
$target = "{target_ip}"
$port = {port}

try {
    $client = New-Object System.Net.Sockets.TcpClient
    $client.Connect($target, $port)
    $client.ReceiveTimeout = 2000
    $stream = $client.GetStream()
    $reader = New-Object System.IO.StreamReader($stream)
    
    # 发送空行触发响应
    $writer = New-Object System.IO.StreamWriter($stream)
    $writer.WriteLine("")
    $writer.Flush()
    
    Start-Sleep -Milliseconds 500
    
    # 读取响应
    $banner = ""
    while ($stream.DataAvailable) {
        $banner += [char]$stream.ReadByte()
    }
    
    Write-Host "Banner: $banner"
    
    $reader.Close()
    $client.Close()
} catch {
    Write-Host "Error: $_"
}
```

### 步骤 3: 使用 PowerShell 高级 Banner 抓取

```powershell
# 带协议识别的 Banner 抓取
function Get-ServiceBanner {
    param(
        [string]$Target,
        [int]$Port,
        [int]$Timeout = 3000
    )
    
    $result = @{
        Target = $Target
        Port = $Port
        Banner = ""
        Protocol = "Unknown"
    }
    
    try {
        $client = New-Object System.Net.Sockets.TcpClient
        $client.Connect($Target, $Port)
        $client.ReceiveTimeout = $Timeout
        $stream = $client.GetStream()
        
        # 根据端口发送协议特定请求
        switch ($Port) {
            21 { $request = "QUIT`r`n"; $result.Protocol = "FTP" }
            22 { $request = "SSH-2.0-Test`r`n"; $result.Protocol = "SSH" }
            25 { $request = "EHLO test`r`n"; $result.Protocol = "SMTP" }
            80 { $request = "HEAD / HTTP/1.0`r`n`r`n"; $result.Protocol = "HTTP" }
            110 { $request = "QUIT`r`n"; $result.Protocol = "POP3" }
            143 { $request = "a1 CAPABILITY`r`n"; $result.Protocol = "IMAP" }
            443 { $request = "HEAD / HTTP/1.0`r`n`r`n"; $result.Protocol = "HTTPS" }
            default { $request = "`r`n" }
        }
        
        if ($request) {
            $bytes = [System.Text.Encoding]::ASCII.GetBytes($request)
            $stream.Write($bytes, 0, $bytes.Length)
            $stream.Flush()
        }
        
        Start-Sleep -Milliseconds 1000
        
        # 读取响应
        $buffer = New-Object byte[] 1024
        $bytesRead = $stream.Read($buffer, 0, 1024)
        $result.Banner = [System.Text.Encoding]::ASCII.GetString($buffer, 0, $bytesRead)
        
        $stream.Close()
        $client.Close()
    } catch {
        $result.Banner = "Error: $_"
    }
    
    return $result
}

# 使用示例
$banner = Get-ServiceBanner -Target "{target_ip}" -Port {port}
Write-Host "Protocol: $($banner.Protocol)"
Write-Host "Banner: $($banner.Banner)"
```

### 步骤 2: 使用 nmap 扫描（跨平台通用）

```powershell
# Windows/Linux/macOS 通用
nmap -sV --script=banner -p {port} {target_ip}
```

### 步骤 2: 解析 Banner 信息

Banner通常包含：
- 服务名称（SSH/HTTP/FTP/MySQL等）
- 版本号
- 操作系统信息
- 时间戳

## 输出格式

文本格式原始Banner信息。

## 成功标志

- 成功连接到目标端口
- 获取到非空响应

## 常见服务 Banner 示例

| 服务 | Banner示例 | 关键信息 |
|------|------------|----------|
| SSH | SSH-2.0-OpenSSH_7.4 | OpenSSH 7.4 |
| HTTP | Server: Apache/2.4.41 | Apache 2.4.41 |
| MySQL | 5.7.29-log | MySQL 5.7.29 |
| Redis | +OK Redis 5.0.7 | Redis 5.0.7 |

## 关联 Skill

- `nmap_fast`: 发现开放端口后使用
