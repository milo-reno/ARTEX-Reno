---
name: clown-src-21
description: "SRC 挖洞状态机与证据契约总纲：scope→profile→collect→优先→假设→验证→证据→报告主循环、6 条 lane 路由、策略层与 playbook 索引。任务开局先加载"
---

> 本文件所有相对路径均相对于 `${SKILL_DIR}/`。

# Clown SRC 6K Skill 2.1（ZCode 适配版）

> 完整移植自 clown-src-6k-skill 2.1。**核心变化相对 1.0：从"手法库"升级为"证据优先状态机"**——
> 一个候选从被发现到被报告，每一步都有结构化状态字段，缺证据即标 incomplete，不许脑补。
> 本文件是根入口；深度路由见 `skills/skill/SKILL.md`；知识库在 `skills/skill/knowledge-base/`。

## 状态机（唯一主循环）

```
scope → profile → collect → normalize → prioritize
      → hypothesis → validate → evidence → report → replay
```

每一步必须写状态记录；因授权、安全、限流、缺前置而无法决策时，以 `blocked` 停止并写明缺什么。

### 状态字段（始终可见）

| 字段 | 含义 |
|------|------|
| `scope_state` | confirmed / incomplete / blocked |
| `profile_state` | 资产、角色、租户、信任边界覆盖情况 |
| `collection_state` | 来源、时间戳、查询、页码、去重键 |
| `hypothesis_state` | 一个资产、一个行为、一个预期不变量 |
| `validation_state` | 基线、变更、响应差分、影响 |
| `evidence_state` | 可复现、已脱敏、可回滚、可报告 |
| `next_action` | 最小有效下一步，或明确停止理由 |

**单假设规则**：一个活跃分支只含一个资产、一个身份、一个对象/状态边界、一个预期不变量、一个停止条件。
当前分支有未决的高价值判断时，禁止开新分支。连续两次无变化验证 → 走路由复盘，不是扩大目标集。

## 六个 primary lane（按信号选一个）

| 信号 | Primary lane |
|------|--------------|
| API 路由、对象、角色、token、schema 边界 | `skills/specialized/api-security/SKILL.md` |
| 支付、订单、配额、券、工作流、状态流转 | `skills/specialized/business-logic-attack/SKILL.md` |
| 宽范围授权目标发现 + 迭代挖洞 | `skills/specialized/src-hunt-lane/SKILL.md` |
| 目标资产清单、技术图谱、攻击面排序 | `skills/specialized/target-profiling/SKILL.md` |
| 提交决策、定级、复现、证据质量 | `skills/specialized/src-report-paradigm/SKILL.md` |
| SQL 注入信号 | `skills/specialized/sqli-sql-injection/SKILL.md` |

`references/experts/` 是可选深度层：由 primary lane 选定，结论必须回到同一假设与证据契约，它不是独立路由。

## 证据契约（每个 lane 都必须保留）

```
scope_ref:       run_id:         asset:          source:
observed_at:     hypothesis:     baseline:       mutation:
response_delta:  state_effect:   impact:         cleanup:
evidence:        status:         next_action:
```

`status` ∈ `confirmed` / `incomplete` / `negative` / `blocked`。
缺证据记为 gap，**永远不许用推断补齐**。

### 证据门（Evidence Gate）——报告的必要条件

全部满足才可报告：授权且在范围内 / 可复现请求或观察 / 有对照或基线 / 明确受影响对象身份租户或业务状态 /
清晰安全影响 / 安全回滚或清理 / 已脱敏的证据引用。缺任一项 → 标 incomplete 并写清下一步。
**扫描器结果、banner、路由名、报错信息都只是线索，不是漏洞。**

## ZCode 环境适配（替代原包的 Grok 契约）

| 原包机制 | ZCode 落地 |
|---------|-----------|
| Grok owns state machine | **主会话**持有状态机；子代理只执行单个 lane/站点分支并回传证据字段 |
| Grok Coordination Contract | 主会话维护上述 7 个状态字段；子代理返回 seed_id + 证据契约后由主会话决定下一动作 |
| **原包的多线程/subagents** | **本机已配专用子代理 `skill-hunter`**（`~\.zcode\agents\skill-hunter.md`）：派单给它即按 src-hunt-lane 深挖一站——开场三步（指纹CVE/JS扒钥匙/shortlist几枪）→ 类型矩阵逐项打勾 → 探针四分类 → 证据契约自检 → 落 `~/SRC\` 并返回四段摘要。派单必给目标+scope；一次一个目标；测绘不派；无 Playwright 工具（登录态目标主会话先抓） |
| `[mcp_servers.fofa/hunter/quake/...]` | 本机测绘用 **`~\.zcode\tools\fofa.py`**（key 同目录 `fofa_key.txt`）；**snoweyes MCP 已注册可用**（`mcp__snoweyes__*` 9 工具：scan/scan_content/fingerprint/dict/params/probe_exec/probe/cache/history，自带 HTTP 引擎）；Kali 中有 subfinder/dnsx/naabu/nuclei 等 |
| SnowEyes 页面采集 | ZCode 用 **Playwright MCP**（`mcp__playwright__browser_*`）替代：snapshot 拿结构、network_requests 拿请求流、evaluate 抽 JS/路由/参数。**但默认不用浏览器**——接口发现/探测/复现全部走脚本（curl / requests / httpx-toolkit），仅在这三种情况开浏览器：页面必须 JS 渲染才有内容、需要真实登录态取接口、需要视觉验证副作用（存储 XSS 回显/页面篡改）。详见 `rules/execution-mode.md` |
| 双槽浏览器脚本 / runtime hooks | 不适用，已跳过（ZCode 自带浏览器会话与权限体系） |
| `Desktop\{任务}_SRC挖洞\` | **`~/SRC\{任务}_SRC挖洞\`**（C 盘空间不足，2026-09-15 用户指定） |
| 主动探测默认关闭 | 保留：主动请求需已确认授权、请求预算、影响估计、回滚规则 |

## 采集层

- 测绘 MCP/脚本只提供**被动候选**；只有来源回答不同问题时才用多个源（不要用多个源重复刷同一问题）。
- 页面、脚本、路由、参数、API、认证、渲染态抽取：优先 Playwright MCP，其次 curl + JS 静态分析。
- 本地解析先归一化成稳定记录（含来源与采集时间），再排序。
- `references/lanes/information-collection.md` 是采集契约。

## 反空转闸（Anti-Idle Gates）

- 路由名、banner、状态码、扫描器命中 = **线索**。
- 连续两次无变化检查 → 必须做假设复盘。
- 反复授权失败 → 换路由或写停止记录。
- 限流 → 暂停该来源，**不构成换源的理由**。
- 当前种子未出决定前，不跑全矩阵。
- 不枚举无关对象或身份。

## 深度资源索引（渐进披露）

| 需要什么 | 打开 |
|---------|------|
| **站内作业顺序（JS 全解析→接口清单→全量高危测试；多站并行/不用浏览器）** | `rules/execution-mode.md` |
| 挖洞范围与节奏（锁面/自由跳/一种子闭环/进站打法 §4） | `rules/dig-scope-workflow.md` |
| 挖什么/力气分配/类型矩阵 | `rules/src-value-hunting.md` |
| 任务夹落盘（D 盘）/ 清理口径 | `rules/desktop-task-folder.md` |
| **报告落盘格式（唯一中文权威，两张表）** | `rules/vuln-report-format.md` |
| 知识库迭代（手法何时进 shortlist） | `rules/hunt-iter.md` |
| 详细路由 + 统一证据字段 | `skills/skill/SKILL.md` |
| **打穿短表（开场几枪）★优先读这份** | **`skills/specialized/src-hunt-lane/references/kill-chains/shortlist.md`**（101 行，比 knowledge-base 版多 4 条杀链） |
| **逐类检查清单 + 实战杀链 ★优先读这份** | **`skills/specialized/src-hunt-lane/references/kill-chains/`**（51 篇；含 3 篇独有：RuoYi getConfig / ashx 组合 / MSSQL-WAF 盲注）。`skills/skill/knowledge-base/` 是同内容旧版，仅作规范位置索引 |
| 策略层（36 篇：证据纪律/攻击链推导/控制缺口/时间盒/盲区预算…） | `references/strategy/00-index.md` |
| 分类技术 playbook（含 WooYun 案例统计） | `references/playbooks/00-index.md` |
| 场景通道（25 篇：SPA/小程序/对象存储/多租户/教育 SSO…） | `references/lanes/` |
| 架构契约（状态机/证据记录/质量规则） | `references/architecture/route-contract.md` |
| **提交决策/定级/复现率/证据质量** | `skills/specialized/src-report-paradigm/SKILL.md` |
| 编排脚本（46 个：init_run/scope/coverage/finding_gate…） | `scripts/orchestration/` |

### 重复内容读取优先级（硬规则）

同一主题存在新旧两版时，**一律先读新增/更新那份**，不要因为先看到旧版就停：

| 主题 | 优先读 | 让位（仅索引/回溯） |
|------|--------|---------------------|
| 知识库 46 篇同名文档 | `src-hunt-lane/references/kill-chains/`（更新，含 4 条新杀链） | `skills/skill/knowledge-base/`（旧版副本） |
| 3 篇独有手法（RuoYi / ashx / MSSQL-WAF） | 只有 `kill-chains/` 有，`knowledge-base/` 没有 | — |
| 规则（测绘/挖什么/任务夹/报告/迭代） | `rules/`（2.1 原版 + 已适配 D 盘） | 无（1.0 的 src-hunting-playbook 已删） |
| 漏洞方法论（idor/ssrf/xss…） | 本机 `.zcode/skills` / `.agents/skills` 已装版（维护过） | `references/experts/`（同源副本，专家深度层可读） |

### 报告权威（避免三处并存打架）

- **落盘版式**（文件名、标题、8 块结构、整包、排版）→ **只认 `rules/vuln-report-format.md`**（中文两张表，落 `~/SRC\`）。
- **提交决策**（这个洞该不该交、定几级、复现率够不够）→ 认 `skills/specialized/src-report-paradigm/SKILL.md` + `references/strategy/03-evidence-discipline.md`。
- `templates/report.md`、`references/templates/report-pentest.md` 是参考模板，与上面冲突时以上两条为准。

### 组件真实可用状态（2026-11-16 核查，别假设都能用）

| 组件 | 状态 |
|------|------|
| `tools/fofa.py`（本机） | ✅ 可用，key 已验证 |
| Kali 工具链（subfinder/dnsx/naabu/nuclei/nmap…） | ✅ 可用 |
| Playwright MCP | ✅ 可用（默认不用，例外才开） |
| **`snoweyes` MCP**（`mcp__snoweyes__*`，9 个工具） | ✅ **已注册 + 实测可用**（对 baidu.com 识别出 `BWS 1.1`）。配置在 `~/.zcode/cli/config.json`（备份 `.snoweyes.bak`），零外部依赖。工具：scan / scan_content / fingerprint / dict / params / probe_exec / probe / cache / history——**自带 HTTP 引擎，不依赖浏览器扩展** |
| snoweyes 浏览器扩展（MV3 v2.0.0） | ✅ **已安装并验证**（2026-11-16）：ID `fkiepdddigcnnmgkfpkpfbmojpjifmpp`（经 SHA256 路径校验，确认从本 skill 的 `extension/` 目录加载）；background service worker 运行中；popup 四个 tab 正常（信息搜集/指纹嗅探/网站解析/配置）。定位 = **browser lane**（仅在需要采集登录后页面 / JS 渲染内容时用；纯 HTTP 场景走 MCP 的 content lane 即可）。在 `edge://extensions` 等内部页打开 popup 会报 `Receiving end does not exist`，属正常（内部页禁止注入 content script），普通网页无此问题 |
| `mcp-servers/` 里的 hunter / quake / threatbook / zoomeye | ⚠️ 适配器代码在，**需各自 API key** 才能启用（key 填到对应 `.env`，格式见 `.env.example`） |
| `runtime/hooks/`、`agents/`、`bin/` | ❌ 未移植（Grok/Claude 专用机制） |
| `scripts/orchestration/` | ✅ 46 个可跑（纯标准库 + mcp） |

## 版本说明

> **权威唯一**：本 skill 是 clown 体系的唯一权威。1.0 中文精简版（`src-hunting-playbook`）已于
> 2026-11-16 删除，其内容（shortlist / field-notes / dig-workflow / src-value-matrix / task-folder /
> report-format / knowledge-iter）已被本 skill 的 `rules/` 与 `skills/skill/knowledge-base/` 完全覆盖。
> 如需回溯 1.0，原包在 `D:\1\clown-src-skill-2.1\安装视频\Grok换机移交\skills\`。

## 安全边界

仅在已授权资产与环境使用。禁止越界、留存密钥、暴露个人数据、无节制爬取、降低可用性、未经批准做不可逆状态变更。
探针尽量只读或可回滚。**本机全局 DoS 禁令优先于任何 playbook 建议。**
