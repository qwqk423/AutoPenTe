---
name: ssl_scan
description: 使用SSLScan或TestSSL检测SSL/TLS配置安全问题
---

# SSL/TLS 安全检测技能

## 平台兼容性

| 平台 | 支持状态 | 说明 |
|------|----------|------|
| Linux | ✅ 完全支持 | testssl.sh/sslscan原生可用 |
| Windows | ✅ 支持 | 使用WSL、替代工具或在线服务 |
| macOS | ⚠️ 部分支持 | sslscan可用，testssl.sh需bash |

## 功能

使用SSLScan或TestSSL工具检测SSL/TLS配置，发现弱加密算法、过期证书等安全问题。

## 前置条件

- 目标开放HTTPS服务（443/8443等）
- 已安装sslscan或testssl.sh（Linux/macOS）或使用替代工具（Windows）

## 工具安装

### Linux

```bash
# Ubuntu/Debian/Kali
sudo apt-get install sslscan

# testssl.sh
git clone https://github.com/drwetter/testssl.sh.git
sudo ln -s $(pwd)/testssl.sh/testssl.sh /usr/local/bin/testssl.sh
```

### Windows

```powershell
# 方案1: 使用 WSL (推荐)
# 在 WSL 中安装
wsl -d Ubuntu -e bash -c "sudo apt-get update && sudo apt-get install -y sslscan"

# 方案2: 使用 Nmap SSL 脚本 (无需额外安装)
# Nmap 自带 ssl-enum-ciphers 脚本

# 方案3: 使用 SSL Labs API (在线检测)
# 无需安装，但需要网络访问

# 方案4: 使用 testssl.sh (需要 Git Bash 或 WSL)
# 下载 Git for Windows: https://git-scm.com/download/win
git clone https://github.com/drwetter/testssl.sh.git
# 在 Git Bash 中运行
```

### macOS

```bash
brew install sslscan testssl
```

## 输入参数

- `target_ip`: 目标 IP 地址
- `port`: HTTPS端口（默认443）

## 使用步骤

#### Linux

### 步骤 1: 使用 sslscan 扫描

```bash
sslscan --xml=- {target_ip}:{port}
```

或使用 testssl.sh：

```bash
testssl.sh --color 0 --quiet {target_ip}:{port}
```

#### Windows

### 步骤 1: 使用 Nmap SSL 脚本（推荐）

```powershell
# Nmap 自带 SSL/TLS 检测脚本
nmap -p {port} --script ssl-enum-ciphers,ssl-heartbleed,ssl-poodle,ssl-dh-params {target_ip}

# 详细SSL检测
nmap -p {port} --script ssl-cert,ssl-enum-ciphers,ssl-heartbleed {target_ip} -oN ssl_scan_result.txt
```

### 步骤 2: 使用 WSL 运行 testssl.sh

```powershell
# 如果已安装 WSL 和 testssl.sh
wsl -d Ubuntu -e testssl.sh --color 0 --quiet {target_ip}:{port}
```

### 步骤 3: 使用 SSL Labs API（在线检测）

```powershell
# PowerShell 调用 SSL Labs API
$host = "{target_ip}"
$apiUrl = "https://api.ssllabs.com/api/v3/analyze?host=$host&publish=off&startNew=on"

# 启动扫描
$scan = Invoke-RestMethod -Uri $apiUrl -Method GET
Write-Host "扫描状态: $($scan.status)"

# 等待扫描完成
while ($scan.status -ne "READY" -and $scan.status -ne "ERROR") {
    Start-Sleep -Seconds 10
    $scan = Invoke-RestMethod -Uri "https://api.ssllabs.com/api/v3/analyze?host=$host" -Method GET
    Write-Host "当前状态: $($scan.status)"
}

# 输出结果
$scan.endpoints | ForEach-Object {
    Write-Host "IP: $($_.ipAddress)"
    Write-Host "Grade: $($_.grade)"
}
```

### 步骤 4: 使用 PowerShell 基础检测

```powershell
# 基础 SSL/TLS 检测
$target = "{target_ip}"
$port = {port}

try {
    $client = New-Object System.Net.Sockets.TcpClient
    $client.Connect($target, $port)
    $stream = $client.GetStream()
    $sslStream = New-Object System.Net.Security.SslStream($stream, $false)
    $sslStream.AuthenticateAsClient($target)
    
    $cert = $sslStream.RemoteCertificate
    $cert2 = New-Object System.Security.Cryptography.X509Certificates.X509Certificate2($cert)
    
    Write-Host "SSL/TLS 版本: $($sslStream.SslProtocol)"
    Write-Host "证书有效期: $($cert2.NotBefore) - $($cert2.NotAfter)"
    Write-Host "证书颁发者: $($cert2.Issuer)"
    Write-Host "证书主题: $($cert2.Subject)"
    Write-Host "是否已过期: $($cert2.NotAfter -lt (Get-Date))"
    
    $sslStream.Close()
    $client.Close()
} catch {
    Write-Host "错误: $_"
}
```

### 步骤 2: 分析SSL配置

检查以下安全项：
- 证书有效期和域名匹配
- SSL/TLS协议版本（禁用SSLv2/SSLv3/TLS1.0）
- 加密算法强度（禁用RC4/MD5/SHA1）
- 证书链完整性
- Heartbleed漏洞

## 输出格式

XML或文本格式，包含SSL配置详情。

## 安全基线

| 检查项 | 安全要求 |
|--------|----------|
| 协议版本 | TLS 1.2+ |
| 弱算法 | 禁用RC4、DES |
| 证书有效期 | 未过期 |
| 证书域名 | 匹配目标 |
| HSTS | 建议启用 |

## 关联 Skill

- `nmap_fast`: 发现HTTPS端口后使用
