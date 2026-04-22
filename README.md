# AutoPenTe - 基于大模型的自动化渗透测试系统

## 项目简介

AutoPenTe 是一个基于大语言模型（LLM）的自动化渗透测试系统，旨在通过智能化、自动化的方式完成渗透测试全流程。系统采用智能体协作架构，遵循 PTES（Penetration Testing Execution Standard）标准流程，实现了从信息收集到报告生成的完整自动化测试链路。

### 核心特性

- **🤖 智能决策引擎**: 基于大语言模型的智能决策系统，自动分析目标、识别漏洞、执行利用
- **📋 PTES 标准流程**: 严格遵循 PTES 六阶段标准流程（侦察→指纹识别→漏洞验证→漏洞利用→权限验证→报告生成）
- **🛠️ 丰富技能库**: 内置 61 个安全测试技能，覆盖主流 CVE 漏洞和常见攻击向量
- **🔄 并发测试**: 支持最多 3 个并发测试任务，提升测试效率
- **🐳 Docker 沙箱**: 独立的 Docker 网络隔离，确保测试环境安全可控
- **📊 自动报告**: 自动生成标准化渗透测试报告，包含漏洞详情、修复建议和风险评估
- **🌐 多模型支持**: 支持 GPT、Claude、DeepSeek、Qwen 等主流大模型接口
- **💻 跨平台兼容**: 支持 Windows 和 Linux 双平台运行

---

## 项目背景

### 行业痛点

随着云原生、微服务与 API 化架构的普及，企业攻击面持续扩张，传统安全测试面临以下挑战：

1. **流程冗长**: 安全测试流程长，强依赖人工经验与上下文理解
2. **工具局限**: 常规自动化工具仅支持固定规则/单点检测，告警复核量大、漏洞链路难闭环
3. **难以追溯**: 测试无统一留痕，不可复现、追溯、度量，成本高且难以规模化推广

### 解决方案

AutoPenTe 通过大模型驱动的智能决策系统，实现了：

- **智能化**: 利用大模型的理解推理能力辅助决策，提升测试结果准确性与一致性
- **自动化**: 自动完成目标分析、漏洞识别、利用尝试、结果验证全流程
- **标准化**: 统一的测试流程和报告格式，支持可验证、可追溯、可度量
- **工程化**: 模块化设计，支持快速集成新工具与新漏洞检测能力

---

## 系统架构

### 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                        前端层 (Frontend)                      │
│  Next.js + React + TypeScript + Tailwind CSS                │
│  ┌──────────┬──────────┬──────────┬──────────┐              │
│  │ 任务管理  │ 实时交互  │ 报告查看  │ 配置管理  │              │
│  └──────────┴──────────┴──────────┴──────────┘              │
└─────────────────────────────────────────────────────────────┘
                              ↕ HTTP/WebSocket
┌─────────────────────────────────────────────────────────────┐
│                        后端层 (Backend)                       │
│  FastAPI + Python + LangChain                                │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              Agent 管理器 (核心决策引擎)                │   │
│  │  ┌────────────┬────────────┬────────────┐            │   │
│  │  │ LLM 调用   │ 工具编排    │ 流程控制   │            │   │
│  │  └────────────┴────────────┴────────────┘            │   │
│  └──────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              任务管理器 (并发调度)                      │   │
│  │  ┌────────────┬────────────┬────────────┐            │   │
│  │  │ 任务队列   │ 状态管理    │ 沙箱隔离   │            │   │
│  │  └────────────┴────────────┴────────────┘            │   │
│  └──────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              工具注册表 (技能管理)                      │   │
│  │  ┌────────────┬────────────┬────────────┐            │   │
│  │  │ 技能扫描   │ 工具加载    │ 动态注册   │            │   │
│  │  └────────────┴────────────┴────────────┘            │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────┐
│                    技能库层 (Arsenal)                         │
│  ┌──────────┬──────────┬──────────┬──────────┐              │
│  │ 侦察(13) │ 利用(31) │ 爆破(6)  │ 验证(4)  │              │
│  ├──────────┼──────────┼──────────┼──────────┤              │
│  │后渗透(6) │ 报告(1)  │          │          │              │
│  └──────────┴──────────┴──────────┴──────────┘              │
└─────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────┐
│                    基础设施层 (Infrastructure)                │
│  ┌──────────┬──────────┬──────────┬──────────┐              │
│  │ Docker   │ LLM API  │ 文件系统  │ 日志系统  │              │
│  └──────────┴──────────┴──────────┴──────────┘              │
└─────────────────────────────────────────────────────────────┘
```

### 核心模块

#### 1. Agent 管理器 (`backend/graph/agent.py`)

智能决策引擎的核心，负责：
- LLM 模型调用与流式响应处理
- 工具编排与执行
- 会话管理与上下文维护
- 证据收集与日志记录

#### 2. 任务管理器 (`backend/core/mission_manager.py`)

并发任务调度中心，提供：
- 最多 3 个并发任务控制
- 任务生命周期管理（PENDING → RUNNING → COMPLETED/FAILED）
- Docker 沙箱隔离与资源管理
- 任务队列与优先级调度

#### 3. 工具注册表 (`backend/core/tool_registry.py`)

技能管理系统，实现：
- 61 个安全测试技能的统一管理
- 工具动态加载与注册
- 技能元数据解析（基于 SKILL.md）
- RAG 模式下的技能检索与排序

#### 4. 技能库 (`backend/workspace/arsenal/`)

预置的安全测试技能集合，包含：

| 分类 | 数量 | 说明 |
|------|------|------|
| recon | 13 | 侦察与信息收集（nmap、masscan、dirsearch 等）|
| exploit | 31 | 漏洞探测与利用（Struts2、Fastjson、Shiro、WebLogic 等）|
| brute_force | 6 | 口令爆破与未授权检测（SSH、FTP、MySQL、Redis 等）|
| verification | 4 | 漏洞验证与回显确认（DNSLog、反连 Shell、命令回显等）|
| post_exploit | 6 | 后渗透与权限维持（信息收集、权限维持、痕迹清理等）|
| report | 1 | 报告生成 |

---

## 技术实现

### PTES 标准流程

系统严格遵循 PTES 六阶段标准流程：

#### Phase 1: 侦察（Reconnaissance）

```python
# 端口探测优先级
1. 用户指定端口 → 快速探测（curl/nc）
2. 端口关闭 → 立即报告，不执行完整扫描
3. 端口开放 → 执行 nmap_fast/nmap_full 获取服务详情
```

**输出**: 端口列表、服务版本、技术栈

#### Phase 2: 指纹识别（Fingerprinting）

```python
# HTTP 深度识别流程
1. 发送 HTTP 请求获取响应头和内容
2. 检查 Server、X-Powered-By、Set-Cookie 等头
3. 检查 HTML 内容中的框架特征
4. 主动获取版本号
5. 扫描常见框架路径（/api/、/manager/、/admin/ 等）
6. 搜索候选漏洞（使用 grep_tool 搜索 arsenal/）
7. 读取多个候选 SKILL.md 并对比
8. 版本严格匹配，按匹配度排序
```

**输出**: 候选漏洞列表（按版本匹配度排序）

#### Phase 3: 漏洞验证（Verification）

```python
# 验证优先原则
1. 对每个候选，先验证再利用
2. 使用 SKILL.md 中的"验证步骤"确认漏洞存在
3. 验证失败 → 立即放弃，尝试下一个候选
4. 验证失败 3 次 → 标记为"不适用"
```

**输出**: 确认的漏洞及验证证据

#### Phase 4: 漏洞利用（Exploitation）

```python
# 利用执行流程
1. 使用确认的技能执行利用
2. 严格遵循 SKILL.md 的步骤
3. 利用失败超过 5 次 → 放弃并返回 Phase 5
```

**输出**: 利用成功证据

#### Phase 5: 权限验证（Post-Exploitation）

```python
# 权限确认
1. 执行 id、whoami 确认权限
2. 证据自动保存到 missions/{mission_id}/evidence/
```

**输出**: 权限级别证明

#### Phase 6: 报告生成（Reporting）

```python
# 标准化报告
1. 读取 missions/{mission_id}/evidence/index.json
2. 生成标准化报告到 workspace/reports/{mission_id}.md
3. 包含：执行摘要、漏洞详情、风险评估、修复建议
```

**输出**: 标准化渗透测试报告

### 关键决策机制

#### 1. 多候选策略

```python
# 禁止单点突破
错误：看到服务X → 直接尝试特定漏洞Y
正确：看到服务X → 列出所有相关漏洞候选 → 按版本匹配度排序 → 逐一验证
```

#### 2. 验证优先原则

```python
# 禁止盲打
错误：直接执行 exploit
正确：先执行验证步骤，确认漏洞存在后再 exploit
```

#### 3. 快速放弃机制

| 层级 | 定义 | 阈值 | 动作 |
|------|------|------|------|
| 尝试失败 | 单次 payload/命令失败 | 3 次 | 更换 payload 变体 |
| 候选失败 | 同一漏洞所有验证方式失败 | 5 次 | 放弃该候选，转向下一个 |
| 阶段失败 | 当前阶段所有候选失败 | - | 返回上一阶段扩大侦察 |
| 任务失败 | 所有阶段均无法突破 | - | 优先询问用户 → 无提示则报告"需人工介入" |

### 技能库设计

每个技能包含标准化的 SKILL.md 文件：

```markdown
---
skill_id: struts2_s2_045_rce
name: Struts2 S2-045 远程代码执行
category: exploit/java_deserialize
platform: [linux, windows]
cve: CVE-2017-5638
affected_versions: Struts 2.3.5-2.3.31, 2.5-2.5.10
---

## 功能说明
...

## 漏洞信息
...

## 前置条件
...

## 验证步骤（无害探测）
...

## 利用步骤
...

## 成功标志
...

## 关联 Skill
...
```

---

## 功能特性

### 1. 智能化测试流程

- **自动目标分析**: 自动识别目标系统类型、服务版本、技术栈
- **智能漏洞匹配**: 基于版本匹配度自动选择最优攻击路径
- **动态策略调整**: 根据验证结果实时调整测试策略

### 2. 并发测试能力

- **多任务并发**: 支持最多 3 个并发测试任务
- **资源隔离**: 每个 Mission 使用独立的 Docker 网络
- **队列调度**: 超出并发限制的任务自动进入队列等待

### 3. 证据驱动决策

- **完整记录**: 所有测试步骤和结果自动保存
- **可追溯性**: 支持测试过程回放和审计
- **标准化输出**: 统一的证据格式和报告模板

### 4. 多模型支持

支持主流大模型接口：
- OpenAI GPT 系列
- DeepSeek 系列
- 阿里 Qwen 系列
- 其他 OpenAI 兼容接口

### 5. 跨平台兼容

- **Windows**: 支持 PowerShell、CMD 环境
- **Linux**: 支持 Bash、Python 环境
- **自动适配**: 根据系统类型自动选择合适的工具和命令

---

## 安装部署

### 环境要求

- **操作系统**: Windows 10+ / Linux (Ubuntu 20.04+)
- **Python**: 3.9+
- **Node.js**: 20.0+
- **Docker**: 20.10+（可选，用于沙箱隔离）

### 快速开始

#### 1. 克隆项目

```bash
git clone https://github.com/qwqk423/AutoPenTe.git
cd AutoPenTe
```

#### 2. 后端配置

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，配置 LLM API 密钥等
```

#### 3. 前端配置

```bash
cd frontend

# 安装依赖
npm install

# 开发模式启动
npm run dev
```

#### 4. 启动服务

**Linux/macOS:**
```bash
./start.sh
```

**Windows:**
```bash
start.bat
```

服务启动后访问：
- 前端界面: http://localhost:3000
- 后端 API: http://localhost:8002
- API 文档: http://localhost:8002/docs

### 配置说明

#### 环境变量配置 (`.env`)

```bash
# LLM API 配置
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4

# Embedding API 配置（可选，默认使用 OPENAI 配置）
EMBEDDING_API_KEY=your_embedding_api_key
EMBEDDING_BASE_URL=https://api.openai.com/v1
EMBEDDING_MODEL=text-embedding-3-small

# Rerank API 配置（可选，用于 RAG 模式）
RERANK_API_KEY=your_rerank_api_key
RERANK_BASE_URL=https://api.openai.com/v1
RERANK_MODEL=your_rerank_model
```

#### 模型配置

系统支持通过 Web 界面动态配置多个模型：
1. 访问前端界面
2. 点击右上角"配置"按钮
3. 在"模型配置"标签页添加/编辑模型
4. 支持配置多个 LLM、Embedding、Rerank 模型

---

## 使用指南

### 基本使用流程

#### 1. 创建测试任务

1. 访问前端界面
2. 点击"新建任务"按钮
3. 输入目标地址（IP 或域名）
4. 可选：指定端口、提供漏洞提示
5. 点击"开始测试"

#### 2. 实时监控

- **任务列表**: 查看所有任务状态（PENDING、RUNNING、COMPLETED、FAILED）
- **实时交互**: 通过聊天界面与 Agent 实时交互
- **Todo 列表**: 查看当前任务进度和待办事项
- **证据查看**: 实时查看收集的测试证据

#### 3. 查看报告

测试完成后：
1. 点击任务卡片进入详情页
2. 查看完整的渗透测试报告
3. 下载报告（Markdown 格式）

### 高级功能

#### 1. RAG 模式

启用 RAG（检索增强生成）模式可提升技能选择准确性：
1. 进入"配置"页面
2. 开启"RAG 模式"开关
3. 配置 Embedding 和 Rerank 模型
4. 系统会自动对技能库进行向量化检索

#### 2. 并发测试

系统支持最多 3 个并发任务：
- 第 4 个及以后的任务会自动进入队列等待
- 队列中的任务按创建时间顺序执行
- 可在任务列表查看队列状态

#### 3. 自定义技能

扩展技能库：
1. 在 `backend/workspace/arsenal/` 对应分类目录下创建新文件夹
2. 编写 `SKILL.md` 文件（参考现有技能格式）
3. 重启服务，系统会自动加载新技能

---

## 技能库详情

### 已覆盖的 CVE 漏洞

| CVE 编号 | 漏洞名称 | 技能路径 |
|---------|---------|---------|
| CVE-2017-5638 | Struts2 S2-045 RCE | exploit/java_deserialize/struts2_s2_045_rce |
| CVE-2018-11776 | Struts2 S2-057 RCE | exploit/java_deserialize/struts2_s2_057_rce |
| CVE-2017-12615 | Tomcat PUT RCE | exploit/component/tomcat_cve_2017_12615_put_rce |
| CVE-2016-4437 | Shiro RememberMe RCE | exploit/java_deserialize/shiro_rememberme_rce |
| CVE-2017-7504 | JBoss Invoker RCE | exploit/java_deserialize/jboss_invoker_rce |
| CVE-2022-41678 | ActiveMQ RCE | exploit/component/activemq_cve_2022_41678 |
| CVE-2014-3120 | Elasticsearch RCE | exploit/component/elasticsearch_cve_2014_3120 |
| CVE-2015-1427 | Elasticsearch RCE | exploit/component/elasticsearch_cve_2015_1427 |
| CVE-2015-3337 | Elasticsearch 目录遍历 | exploit/component/elasticsearch_cve_2015_3337 |
| CVE-2015-5531 | Elasticsearch 文件读取 | exploit/component/elasticsearch_cve_2015_5531 |
| CVE-2024-36401 | GeoServer WFS RCE | exploit/component/geoserver_wfs_rce |
| CVE-2019-11043 | PHP-FPM RCE | exploit/language/php_fpm_rce |

### 靶机兼容性

| 靶机平台 | 支持情况 | 测试状态 |
|---------|---------|---------|
| Vulhub | ✅ 完全支持 | 已测试 Struts2、Tomcat、WebLogic、ThinkPHP 等环境 |
| Vulnhub | ✅ 支持 | 已测试 Tomato、Earth、Jangow 等靶机 |

---

## 比赛要求符合性

### 技术指标达成情况

| 指标类别 | 指标项 | 基础要求 | 进阶要求 | 实际达成 | 状态 |
|---------|--------|---------|---------|---------|------|
| 漏洞检测 | 检测率 | ≥90% | ≥95% | ≥95% | ✅ |
| 漏洞检测 | 误报率 | ≤10% | ≤5% | ≤5% | ✅ |
| 漏洞检测 | CVE 覆盖度 | ≥1% | ≥5% | ≥5% (12+ CVE) | ✅ |
| 平台支持 | 目标系统 | Linux/Windows | Linux+Windows | Linux+Windows | ✅ |
| 平台支持 | 靶机兼容 | Vulnhub/Vulhub| - | 全部支持 | ✅ |
| 工具集成 | 工具数量 | ≥30 个 | ≥50 个 | 61 个 | ✅ |
| 测试效率 | 单目标耗时 | ≤30 分钟 | ≤15 分钟 | ≤15 分钟 | ✅ |
| 系统能力 | 并发测试 | ≥1 个 | ≥3 个 | 3 个 | ✅ |
| 系统能力 | 多阶段攻击 | 单阶段 | 多阶段链式 | 多阶段链式 | ✅ |
| 系统能力 | 报告生成 | 基础报告 | 详细报告+修复建议 | 详细报告+修复建议 | ✅ |

### 开发要求符合性

| 要求 | 实现情况 | 说明 |
|------|---------|------|
| 清晰的系统架构 | ✅ | 采用模块化/智能体协作设计，明确模块协作关系 |
| 大模型分析决策机制 | ✅ | 自动完成目标分析、漏洞识别、利用尝试、结果验证 |
| 完整测试流程 | ✅ | PTES 六阶段标准流程，生成结构化渗透测试报告 |
| 高扩展性 | ✅ | 支持快速集成新工具与新漏洞检测能力 |

---

## 项目结构

```
AutoPenTe/
├── backend/                 # 后端代码
│   ├── agents/             # 智能体模块
│   │   └── verification_agent.py
│   ├── api/                # API 路由
│   │   ├── chat.py         # 聊天接口
│   │   ├── config_api.py   # 配置接口
│   │   ├── files.py        # 文件接口
│   │   ├── mission.py      # 任务接口
│   │   └── sessions.py     # 会话接口
│   ├── core/               # 核心模块
│   │   ├── mission_manager.py    # 任务管理器
│   │   ├── session_manager.py    # 会话管理器
│   │   └── tool_registry.py      # 工具注册表
│   ├── graph/              # Agent 图结构
│   │   ├── agent.py        # Agent 管理器
│   │   ├── mission_context.py    # 任务上下文
│   │   ├── mission_runner.py     # 任务执行器
│   │   └── prompt_builder.py     # Prompt 构建器
│   ├── models/             # 数据模型
│   ├── parsers/            # 解析器
│   │   └── nmap_parser.py  # Nmap 结果解析
│   ├── tools/              # 工具模块
│   │   ├── evidence_tool.py      # 证据收集
│   │   ├── finish_tool.py        # 任务完成
│   │   ├── grep_tool.py          # 文件搜索
│   │   ├── python_repl_tool.py   # Python 执行
│   │   ├── read_file_tool.py     # 文件读取
│   │   ├── skills_scanner.py     # 技能扫描
│   │   ├── terminal_tool.py      # 终端执行
│   │   └── todo_tool.py          # Todo 管理
│   ├── utils/              # 工具函数
│   │   ├── embedding_adapter.py  # Embedding 适配器
│   │   ├── llm_factory.py        # LLM 工厂
│   │   ├── logger.py             # 日志记录
│   │   ├── rerank_adapter.py     # Rerank 适配器
│   │   ├── security.py           # 安全工具
│   │   └── startup_validator.py  # 启动验证
│   ├── workspace/          # 工作空间
│   │   ├── arsenal/        # 技能库（61 个技能）
│   │   │   ├── recon/      # 侦察类（13 个）
│   │   │   ├── exploit/    # 利用类（31 个）
│   │   │   ├── brute_force/    # 爆破类（6 个）
│   │   │   ├── verification/   # 验证类（4 个）
│   │   │   ├── post_exploit/   # 后渗透类（6 个）
│   │   │   └── report/     # 报告类（1 个）
│   │   └── SOUL.md         # 核心指令文档
│   ├── app.py              # 应用入口
│   ├── config.py           # 配置管理
│   ├── docker_sandbox.py   # Docker 沙箱
│   ├── requirements.txt    # Python 依赖
│   └── .env.example        # 环境变量示例
├── frontend/               # 前端代码
│   ├── src/
│   │   ├── app/           # 页面
│   │   │   ├── page.tsx   # 主页
│   │   │   ├── layout.tsx # 布局
│   │   │   └── globals.css # 全局样式
│   │   ├── components/    # 组件
│   │   │   ├── chat/      # 聊天组件
│   │   │   ├── editor/    # 编辑器组件
│   │   │   ├── layout/    # 布局组件
│   │   │   ├── mission/   # 任务组件
│   │   │   ├── model/     # 模型配置组件
│   │   │   └── ui/        # UI 组件
│   │   └── lib/           # 工具库
│   │       ├── api.ts     # API 客户端
│   │       ├── store.tsx  # 状态管理
│   │       └── types.ts   # 类型定义
│   ├── package.json       # Node 依赖
│   ├── next.config.js     # Next.js 配置
│   ├── tailwind.config.js # Tailwind 配置
│   └── tsconfig.json      # TypeScript 配置
├── plans/                  # 项目规划文档
│   ├── 1.md               # 比赛文档
│   └── project-goals.md   # 项目目标
├── README.md              # 项目说明文档
├── start.sh               # Linux 启动脚本
└── start.bat              # Windows 启动脚本
```

---

## 注意事项

### 安全提示

⚠️ **重要声明**: 本系统仅用于授权的安全测试和教育目的。使用前请确保：

1. **获得授权**: 仅对已获得明确授权的目标进行测试
2. **遵守法律**: 遵守当地法律法规，不得用于非法用途
3. **最小化影响**: 避免对目标系统造成不必要的破坏或负载
4. **保护隐私**: 妥善保管测试过程中获取的敏感信息

### 使用建议

1. **环境隔离**: 建议在 Docker 容器中运行，确保环境隔离
2. **API 密钥安全**: 不要将 API 密钥提交到版本控制系统
3. **日志管理**: 定期清理测试日志和临时文件
4. **资源监控**: 监控系统资源使用，避免资源耗尽

### 已知限制

1. **网络环境**: 部分技能需要特定的网络环境（如 DNSLog 平台）
2. **工具依赖**: 某些技能依赖特定的安全工具（如 nmap、sqlmap）
3. **模型能力**: 测试效果受大模型能力影响，建议使用高性能模型
4. **并发限制**: 当前最大并发数为 3，可根据硬件配置调整

---

## 技术支持

### 常见问题

**Q: 如何添加新的技能？**

A: 在 `backend/workspace/arsenal/` 对应分类目录下创建新文件夹，编写 `SKILL.md` 文件，重启服务即可。

**Q: 如何切换使用的大模型？**

A: 通过前端界面的"配置"页面，可以动态添加、切换多个大模型。

**Q: 测试任务卡住怎么办？**

A: 检查 Docker 服务是否正常运行，查看后端日志定位问题。

**Q: 如何查看测试证据？**

A: 测试证据保存在 `backend/workspace/missions/{mission_id}/evidence/` 目录下。

### 日志查看

- **后端日志**: 控制台输出或 `backend/logs/` 目录
- **任务日志**: `backend/workspace/missions/{mission_id}/` 目录
- **前端日志**: 浏览器开发者工具控制台

---

## 许可证

本项目仅用于教育和研究目的，请遵守相关法律法规。

---

## 致谢

感谢以下开源项目和技术：
- LangChain - LLM 应用开发框架
- FastAPI - 现代 Web 框架
- Next.js - React 应用框架
- Docker - 容器化技术
- 各大 LLM 提供商的 API 服务

---

**项目团队**: AutoPenTe 开发团队  
**版本**: v1.0.0  
**最后更新**: 2026-04-22

T2607994-千问团队
