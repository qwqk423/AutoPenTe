---
name: nmap_fast
description: 对目标IP进行快速端口扫描(TOP 1000端口)，发现开放端口和服务
---

# nmap 快速扫描技能

## 平台兼容性

| 平台 | 兼容性 | 安装方式 |
|------|--------|----------|
| Linux | ✅ 原生支持 | `apt install nmap` / `yum install nmap` |
| Windows | ✅ 完全支持 | Chocolatey / 官方安装包 |
| macOS | ✅ 原生支持 | `brew install nmap` |

## 功能

对目标主机进行快速端口扫描，发现开放端口、运行服务和版本信息。

## 前置条件

- 目标IP可达（网络连通）
- 扫描权限（本地测试环境）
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

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| target_ip | string | 是 | 目标 IP 地址（如 172.18.0.2） |
| ports | string | 否 | 指定端口范围（默认 TOP 1000） |

## 使用步骤

### 步骤 1: 执行 nmap 快速扫描

使用 `terminal` 工具执行以下命令：

```bash
nmap -sV -T4 --top-ports 1000 --version-intensity 5 -oX - {target_ip}
```

参数说明：
- `-sV`: 检测服务版本
- `-T4`: 扫描速度模板（1-5，4为较快）
- `--top-ports 1000`: 扫描最常见的1000个端口
- `--version-intensity 5`: 版本检测级别（1-9）
- `-oX -`: 输出 XML 格式到标准输出

### 步骤 2: 解析扫描结果

nmap 输出会自动解析为结构化 JSON，提取以下信息：
- 开放端口列表
- 服务名称和版本
- 操作系统指纹（如果有）

### 步骤 3: 识别关键服务

根据扫描结果识别高价值目标：

| 端口 | 服务类型 | 常见漏洞 |
|------|----------|----------|
| 80/443 | Web 服务 | 各类 Web 漏洞 |
| 8080/8443 | Tomcat/Jetty | CVE-2017-12615, 弱口令 |
| 3306 | MySQL | 未授权访问, 弱口令 |
| 5432 | PostgreSQL | 未授权访问 |
| 27017 | MongoDB | 未授权访问 |
| 6379 | Redis | 未授权访问 |
| 9200 | Elasticsearch | 历史RCE/文件读取 |
| 7001 | Weblogic | 反序列化漏洞 |
| 8161 | ActiveMQ | 未授权访问 |

## 输出格式

```json
{
  "hosts": [{
    "address": "172.18.0.2",
    "ports": [
      {
        "portid": "8080", 
        "protocol": "tcp", 
        "state": "open",
        "service": {
          "name": "http", 
          "product": "Apache Tomcat", 
          "version": "7.0.79"
        }
      }
    ]
  }]
}
```

## 成功标志

- 扫描命令执行成功（返回码 0）
- 成功识别至少一个开放端口
- XML 格式输出可被解析器正确解析

## 下一步建议

根据扫描结果：
1. 发现 Web 服务（80/443/8080）→ 使用 `whatweb_detect` 进行指纹识别
2. 发现 Tomcat（8080）→ 使用 `http_method_check` 检测 PUT，然后 `tomcat_cve_2017_12615_put_rce` 利用；同时可尝试 `tomcat_mgr_brute`
3. 发现 Struts2 特征 → 使用 `struts2_s2_045_rce` 或 `struts2_s2_057_rce`
4. 发现 Shiro 特征 → 使用 `shiro_rememberme_rce`
5. 发现 SSH（22）→ 使用 `ssh_brute_force`
6. 发现 FTP（21）→ 使用 `ftp_anonymous_or_brute`
7. 发现 MySQL（3306）→ 使用 `mysql_weak_password`
8. 发现 Redis（6379）→ 使用 `redis_unauth_exploit`
9. 发现 MongoDB（27017）→ 使用 `mongodb_unauth`
10. 发现 Elasticsearch（9200）→ 使用 `elasticsearch_enum` 探测版本，再选对应 CVE 技能

## 注意事项

1. **扫描速度**: `-T4` 在大多数网络环境下平衡了速度和隐蔽性
2. **端口范围**: 如需全端口扫描，改用 `nmap_full` Skill
3. **误报处理**: 部分防火墙可能导致端口状态显示为 `filtered`
4. **性能优化**: 多个目标建议并发执行（最多3个并发）
5. **Windows环境**: 使用nmap时需以管理员身份运行CMD或PowerShell以获得完整功能

## 关联 Skill

| Skill | 触发条件 |
|-------|----------|
| nmap_full | 需要全端口扫描时 |
| whatweb_detect | 发现 Web 服务时 |
| banner_grab | 需要更详细的服务信息时 |
| vuln_scan_nuclei | 识别服务后快速漏洞探测 |
