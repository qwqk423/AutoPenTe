---
name: elasticsearch_enum
description: Elasticsearch 版本、集群、插件信息探测
---

# Elasticsearch 枚举探测

## 平台兼容性

| 平台 | 兼容性 | 说明 |
|------|--------|------|
| Linux | ✅ 完全支持 | python_repl原生可用 |
| Windows | ✅ 完全支持 | python_repl原生可用 |
| macOS | ✅ 完全支持 | python_repl原生可用 |

## 用途

本 Skill 用于探测 Elasticsearch 的版本号、集群名称、节点信息、已安装插件等，为后续选择正确的 CVE 利用技能提供决策依据。

## 使用步骤

### 步骤 1: 基础信息探测

```python
import urllib.request
import json

target_ip = "{target_ip}"

endpoints = [
    ("基本信息", f"http://{target_ip}:9200/"),
    ("集群健康", f"http://{target_ip}:9200/_cluster/health"),
    ("节点信息", f"http://{target_ip}:9200/_nodes"),
    ("索引列表", f"http://{target_ip}:9200/_cat/indices?v"),
]

for desc, url in endpoints:
    print(f"\n[*] {desc}: {url}")
    try:
        req = urllib.request.Request(url, method='GET')
        with urllib.request.urlopen(req, timeout=10) as response:
            data = response.read().decode('utf-8')
            print(data[:2000])
    except Exception as e:
        print(f"[!] 错误: {e}")
```

### 步骤 2: 插件探测

```python
import urllib.request
import json

target_ip = "{target_ip}"
url = f"http://{target_ip}:9200/_nodes?plugin=true"

try:
    req = urllib.request.Request(url, method='GET')
    with urllib.request.urlopen(req, timeout=10) as response:
        data = json.loads(response.read().decode('utf-8'))
        for node_id, node_info in data.get('nodes', {}).items():
            print(f"\n[+] 节点: {node_info.get('name', 'unknown')}")
            plugins = node_info.get('plugins', [])
            if plugins:
                for plugin in plugins:
                    print(f"    - {plugin.get('name', 'unknown')}: {plugin.get('version', 'unknown')}")
            else:
                print("    无插件信息")
except Exception as e:
    print(f"[!] 错误: {e}")
```

### 步骤 3: 常见 Site Plugin 探测

```python
import urllib.request

target_ip = "{target_ip}"
site_plugins = ["head", "bigdesk", "kopf", "hq", "elasticsearch-kopf", "elasticsearch-head"]

for plugin in site_plugins:
    url = f"http://{target_ip}:9200/_plugin/{plugin}/"
    try:
        req = urllib.request.Request(url, method='GET')
        with urllib.request.urlopen(req, timeout=10) as response:
            if response.status == 200:
                print(f"[+] 发现 site plugin: {plugin}")
    except Exception:
        pass
```

## 输出解读

| 字段 | 意义 |
|------|------|
| `version.number` | 决定使用哪个 CVE 技能 |
| `cluster_name` | 集群标识 |
| plugins 列表 | 判断是否存在 CVE-2015-3337 利用条件 |

## 版本-CVE 对应决策

| 版本 | 推荐技能 |
|------|----------|
| < 1.2.0 | `elasticsearch_cve_2014_3120` |
| 1.3.x - 1.4.2 | `elasticsearch_cve_2015_1427` |
| 存在 site plugin | `elasticsearch_cve_2015_3337` |
| ≤ 1.6.1 | `elasticsearch_cve_2015_5531` |

## 关联Skill

- `nmap_fast`: 发现9200端口
- `banner_grab`: 服务识别
- `elasticsearch_cve_2014_3120`: 老版本RCE
- `elasticsearch_cve_2015_1427`: Groovy RCE
- `elasticsearch_cve_2015_3337`: 任意文件读取
- `elasticsearch_cve_2015_5531`: 目录遍历
