---
name: http_method_check
description: 检测目标URL支持的HTTP方法，发现PUT/DELETE等危险方法
---

# HTTP方法检测技能

## 平台兼容性

| 平台 | 支持状态 | 说明 |
|------|----------|------|
| Linux | ✅ 完全支持 | python_repl原生可用 |
| Windows | ✅ 完全支持 | python_repl原生可用 |
| macOS | ✅ 完全支持 | python_repl原生可用 |

> **注意**: 本Skill使用 `python_repl` 工具替代curl，确保跨平台一致性

## 功能

检测目标URL支持的HTTP方法，识别不安全的HTTP方法（如PUT、DELETE、TRACE等）。

## 前置条件

- 目标开放Web服务
- 网络可访问

## 工具说明

### Linux
- `curl`: 通常预装
- `grep`: 通常预装

### Windows
- `curl`: Windows 10 1803+ 自带，旧版需下载
- `PowerShell`: 内置 Invoke-WebRequest/Invoke-RestMethod

## 输入参数

- `target_url`: 目标 URL

## 使用步骤

使用 `python_repl` 工具:

### 步骤 1: 使用 OPTIONS 方法检测

```python
import urllib.request

target_url = "{target_url}"

print("[*] 使用 OPTIONS 方法检测...")

try:
    req = urllib.request.Request(target_url, method='OPTIONS')
    with urllib.request.urlopen(req, timeout=10) as response:
        print(f"[*] 状态码: {response.status}")
        
        # 获取Allow和Public头
        allow_header = response.headers.get('Allow', '')
        public_header = response.headers.get('Public', '')
        
        if allow_header:
            print(f"[+] Allow头: {allow_header}")
        if public_header:
            print(f"[+] Public头: {public_header}")
            
        # 解析支持的方法
        supported_methods = []
        if allow_header:
            supported_methods = [m.strip().upper() for m in allow_header.split(',')]
            print(f"\n[*] 服务器支持的方法: {', '.join(supported_methods)}")
            
except urllib.error.HTTPError as e:
    print(f"[!] HTTP错误: {e.code} - {e.reason}")
    # 某些服务器OPTIONS也会返回Allow头
    allow_header = e.headers.get('Allow', '')
    if allow_header:
        print(f"[+] Allow头: {allow_header}")
except urllib.error.URLError as e:
    print(f"[!] 连接错误: {e.reason}")
except Exception as e:
    print(f"[!] 错误: {e}")
```

### 步骤 2: 测试危险方法

```python
import urllib.request

target_url = "{target_url}"

# 要测试的HTTP方法
methods = ['GET', 'HEAD', 'POST', 'PUT', 'DELETE', 'OPTIONS', 'TRACE', 'PATCH', 'CONNECT']

# 危险方法列表
dangerous_methods = ['PUT', 'DELETE', 'TRACE', 'CONNECT', 'PROPFIND', 'PROPPATCH', 'MKCOL', 'COPY', 'MOVE']

print("=== HTTP方法检测结果 ===\n")

results = {}

for method in methods:
    test_url = f"{target_url}/test_{method.lower()}.txt"
    
    try:
        if method in ['PUT', 'POST', 'PATCH']:
            # 这些方法需要body
            req = urllib.request.Request(
                test_url,
                data=b'test content',
                headers={'Content-Type': 'text/plain'},
                method=method
            )
        else:
            req = urllib.request.Request(test_url, method=method)
            
        with urllib.request.urlopen(req, timeout=10) as response:
            status = response.status
            results[method] = status
            
            if status < 400:
                if method in dangerous_methods:
                    print(f"[!] {method:10} : {status} [危险方法允许!] ⚠️")
                else:
                    print(f"[+] {method:10} : {status} [允许]")
            else:
                print(f"[-] {method:10} : {status} [拒绝]")
                
    except urllib.error.HTTPError as e:
        results[method] = e.code
        if e.code == 405:
            print(f"[-] {method:10} : {e.code} [方法不被允许]")
        elif e.code >= 400:
            print(f"[-] {method:10} : {e.code} [拒绝]")
        else:
            print(f"[*] {method:10} : {e.code} [{e.reason}]")
            
    except urllib.error.URLError as e:
        print(f"[!] {method:10} : 连接错误 - {e.reason}")
    except Exception as e:
        print(f"[!] {method:10} : 错误 - {e}")

# 总结危险方法
print("\n=== 安全评估 ===")
dangerous_found = [m for m in dangerous_methods if m in results and results[m] < 400]

if dangerous_found:
    print(f"[!] 发现危险HTTP方法: {', '.join(dangerous_found)}")
    print("[!] 建议: 禁用不必要的方法以减少攻击面")
else:
    print("[+] 未发现明显危险的HTTP方法")

# 特别检查TRACE (XST漏洞)
if 'TRACE' in results and results['TRACE'] < 400:
    print("\n[!] 警告: TRACE方法允许，可能存在XST (Cross-Site Tracing) 漏洞!")
    print("[!] 建议: 在服务器配置中禁用TRACE方法")
```

### 步骤 3: 完整的 HTTP 方法检测脚本 (PowerShell)

```powershell
function Test-HttpMethods {
    param(
        [string]$Url
    )
    
    $methods = @("GET", "HEAD", "POST", "PUT", "DELETE", "OPTIONS", "TRACE", "PATCH", "CONNECT", "PROPFIND", "PROPPATCH", "MKCOL", "COPY", "MOVE", "LOCK", "UNLOCK")
    
    Write-Host "=== HTTP 方法检测: $Url ===" -ForegroundColor Cyan
    
    # OPTIONS 预检
    try {
        $optionsResponse = Invoke-WebRequest -Uri $Url -Method OPTIONS -ErrorAction SilentlyContinue
        Write-Host "`nOPTIONS 响应:"
        Write-Host "  Allow: $($optionsResponse.Headers['Allow'])"
        Write-Host "  Public: $($optionsResponse.Headers['Public'])"
    } catch {}
    
    # 测试各方法
    Write-Host "`n方法测试结果:"
    foreach ($method in $methods) {
        try {
            if ($method -in @("PUT", "POST", "PATCH")) {
                $response = Invoke-WebRequest -Uri "$Url/test$method.txt" -Method $method -Body "test" -ErrorAction Stop
            } else {
                $response = Invoke-WebRequest -Uri "$Url/test$method.txt" -Method $method -ErrorAction Stop
            }
            
            $statusCode = $response.StatusCode
            if ($statusCode -lt 400) {
                Write-Host "  $method : $statusCode [允许]" -ForegroundColor Red
            } else {
                Write-Host "  $method : $statusCode [拒绝]" -ForegroundColor Green
            }
        } catch {
            $statusCode = $_.Exception.Response.StatusCode.value__
            if ($statusCode) {
                if ($statusCode -lt 400) {
                    Write-Host "  $method : $statusCode [可能允许]" -ForegroundColor Yellow
                } else {
                    Write-Host "  $method : $statusCode [拒绝]" -ForegroundColor Green
                }
            } else {
                Write-Host "  $method : 错误" -ForegroundColor Gray
            }
        }
    }
}

# 使用示例
Test-HttpMethods -Url "{target_url}"
```

## 输出格式

文本格式，显示支持的方法列表。

## 危险HTTP方法

| 方法 | 风险 | 说明 |
|------|------|------|
| PUT | 高危 | 可上传文件，导致RCE |
| DELETE | 高危 | 可删除文件 |
| TRACE | 中危 | 可能用于XSS攻击 |
| CONNECT | 中危 | 可能用于代理 |
| PROPFIND | 中危 | WebDAV方法，信息泄露 |

## 14个靶机关联

| 靶机 | 利用的HTTP方法 |
|------|----------------|
| Tomcat CVE-2017-12615 | PUT |

## 关联 Skill

- `nmap_fast`: 发现Web服务后使用
- `tomcat_cve_2017_12615_put_rce`: 发现PUT方法后尝试利用
