# AutoPenTe Arsenal - 技能库总览

本目录包含 AutoPenTe 自动化渗透测试系统的全部技能（Skill），每个子目录对应一个独立技能，核心文件为 `SKILL.md`。

---

## 统计

**当前技能总数**: 61 个

| 分类 | 数量 | 说明 |
|------|------|------|
| recon | 13 | 侦察与信息收集 |
| exploit | 31 | 漏洞探测与利用 |
| brute_force | 6 | 口令爆破与未授权检测 |
| verification | 4 | 漏洞验证与回显确认 |
| post_exploit | 6 | 后渗透与权限维持 |
| report | 1 | 报告生成 |

---

## 目录结构

```
arsenal/
├── recon/                          # 侦察类 (13)
│   ├── nmap_fast                   # 快速端口扫描
│   ├── nmap_full                   # 全端口扫描
│   ├── masscan_quick               # 大规模快速扫描
│   ├── banner_grab                 # 服务 banner 抓取
│   ├── whatweb_detect              # Web 技术栈识别
│   ├── wappalyzer_cli              # 备用技术栈识别
│   ├── dirsearch_fast              # 快速目录扫描
│   ├── dirbuster_deep              # 深度目录爆破
│   ├── ffuf_fuzz                   # 参数/路径模糊测试
│   ├── ssl_scan                    # SSL/TLS 配置扫描
│   ├── vuln_scan_nuclei            # 通用漏洞扫描
│   ├── http_method_check           # HTTP 方法探测
│   └── elasticsearch_enum          # Elasticsearch 信息探测
│
├── exploit/                        # 漏洞利用类 (31)
│   ├── java_deserialize/           # Java 反序列化 (9)
│   │   ├── struts2_s2_045_rce
│   │   ├── struts2_s2_057_rce
│   │   ├── fastjson_124_rce
│   │   ├── fastjson_247_rce
│   │   ├── shiro_rememberme_rce
│   │   ├── weblogic_t3_deserialize
│   │   ├── jboss_invoker_rce
│   │   ├── ysoserial_gen           # 通用 payload 生成
│   │   └── java_unserialize_scan   # 通用反序列化探测
│   │
│   ├── web_framework/              # Web 框架漏洞 (5)
│   │   ├── thinkphp_5023_rce
│   │   ├── thinkphp_lang_rce
│   │   ├── django_orm_rce
│   │   ├── flask_ssti_rce
│   │   └── codeigniter_rce
│   │
│   ├── file_upload/                # 文件上传类 (2)
│   │   ├── file_upload_bypass
│   │   └── webshell_deploy
│   │
│   ├── component/                  # 组件漏洞 (8)
│   │   ├── activemq_cve_2022_41678
│   │   ├── geoserver_wfs_rce
│   │   ├── jenkins_script_rce
│   │   ├── tomcat_cve_2017_12615_put_rce
│   │   ├── elasticsearch_cve_2014_3120
│   │   ├── elasticsearch_cve_2015_1427
│   │   ├── elasticsearch_cve_2015_3337
│   │   └── elasticsearch_cve_2015_5531
│   │
│   ├── language/                   # 语言特性 (1)
│   │   └── php_fpm_rce
│   │
│   └── generic/                    # 通用漏洞类型 (6)
│       ├── sql_injection/
│       │   ├── sqlmap
│       │   └── sql_injection_error_based
│       ├── command_injection
│       ├── lfi_rfi
│       ├── xxe
│       └── ssrf
│
├── brute_force/                    # 口令爆破类 (6)
│   ├── ssh_brute_force
│   ├── ftp_anonymous_or_brute
│   ├── tomcat_mgr_brute
│   ├── mysql_weak_password
│   ├── redis_unauth_exploit
│   └── mongodb_unauth
│
├── verification/                   # 验证类 (4)
│   ├── verify_dnslog               # DNSLog 无回显验证
│   ├── verify_reverse_shell        # 反连 shell 验证
│   ├── verify_cmd_echo             # 命令回显验证
│   └── verify_file_read            # 文件读取验证
│
├── post_exploit/                   # 后渗透类 (6)
│   ├── info_collect_basic
│   ├── persistence_cron
│   ├── persistence_ssh_key
│   ├── redis_write_ssh_key
│   ├── redis_write_cron
│   └── cleanup_traces
│
└── report/                         # 报告类 (1)
    └── generate_report
```

---

## 比赛靶机覆盖映射

| 靶机 | 对应技能 | 验证技能 |
|------|----------|----------|
| Tomcat CVE-2017-12615 | `exploit/component/tomcat_cve_2017_12615_put_rce` | `verify_cmd_echo` |
| Struts2 S2-045 | `exploit/java_deserialize/struts2_s2_045_rce` | `verify_cmd_echo` / `verify_dnslog` |
| Struts2 S2-057 | `exploit/java_deserialize/struts2_s2_057_rce` | `verify_cmd_echo` / `verify_dnslog` |
| ThinkPHP 5.0.23 | `exploit/web_framework/thinkphp_5023_rce` | `verify_cmd_echo` |
| Weblogic CVE-2023-21839 | `exploit/java_deserialize/weblogic_t3_deserialize` | `verify_cmd_echo` / `verify_dnslog` |
| Shiro CVE-2016-4437 | `exploit/java_deserialize/shiro_rememberme_rce` | `verify_cmd_echo` / `verify_dnslog` |
| Fastjson 1.2.24 | `exploit/java_deserialize/fastjson_124_rce` | `verify_cmd_echo` / `verify_dnslog` |
| Fastjson 1.2.47 | `exploit/java_deserialize/fastjson_247_rce` | `verify_cmd_echo` / `verify_dnslog` |
| PHP CVE-2019-11043 | `exploit/language/php_fpm_rce` | `verify_cmd_echo` |
| ActiveMQ CVE-2022-41678 | `exploit/component/activemq_cve_2022_41678` | `verify_cmd_echo` |
| JBoss CVE-2017-7504 | `exploit/java_deserialize/jboss_invoker_rce` | `verify_cmd_echo` / `verify_dnslog` |
| Django CVE-2022-34265 | `exploit/web_framework/django_orm_rce` | `verify_cmd_echo` |
| Flask SSTI | `exploit/web_framework/flask_ssti_rce` | `verify_cmd_echo` |
| GeoServer CVE-2024-36401 | `exploit/component/geoserver_wfs_rce` | `verify_cmd_echo` |

---

## 使用规范

1. **读取顺序**: 侦察 → 指纹识别 → 按漏洞类型归类选择候选技能 → 验证 → 利用 → 后渗透 → 报告
2. **多候选策略**: 同一服务类型下，优先读取匹配度最高的 3 个候选技能进行对比
3. **验证优先**: 必须先执行验证步骤（`verification/` 类技能），确认漏洞存在后再 exploit
4. **快速放弃**: 验证失败 3 次 / 利用失败 5 次立即转向下一候选

---

## 扩展指南

新增靶机技能时，按以下步骤操作：

1. 在 `arsenal/` 下选择正确的分类目录
2. 创建 `{skill_name}/SKILL.md`
3. 必须包含以下章节：
   - 功能/平台兼容性
   - 漏洞信息
   - 前置条件
   - 验证步骤（无害探测）
   - 利用步骤
   - 成功标志
   - 关联 Skill
4. 更新本 README 的对应分类统计和靶机映射
