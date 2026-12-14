---
name: base-router
description: 渗透任务总纲:三库协同路由、证据契约、力气分配、最小伤害。任何目标任务开始前先加载本技能。
---

# 渗透总纲（三库协同 + 证据纪律）

本 skill 是入口路由。任何渗透任务开局先读本页，判断当前阶段，再按下方路由表加载对应 skill。
本文件所有相对路径均相对于 `${SKILL_DIR}/`。

## 一、路由表（按信号）

| 信号 | 下一步 |
|---|---|
| 任务刚建立、范围/目标未明确 | 加载 `clown-src-21`，按其主循环 scope → profile 开始 |
| 需要攻击面优先级 / 攻击链推导 | 加载 `clown-src-21` 后读 `${SKILL_DIR}/../clown-src-21/references/strategy/01-attack-priority.md`、`06-attack-chain-derivation.md` |
| 需要资产测绘 / 子域 / 端口 / 指纹 | `recon-full` |
| 需要判断"测什么、先打什么" | `clown-src-21` 策略层 + `src-hunter` 的 19 类 playbook 索引 |
| SQL 报错 / 回显像 SQL / 查询参数 | 先 `sql-injection-methodology`，要 payload 深度再 `sqli-sql-injection` |
| 登录 / JWT / OAuth / 重置密码 | `jwt-attack-methodology` / `oauth-sso-attack`，深度 `jwt-oauth-token-attacks` / `authbypass-authentication-flaws` |
| 上传点 / 解析链 | `file-upload-methodology` |
| URL 参数 / 图片加载 / 导入远程内容 | 先 `ssrf-methodology`，深度 `ssrf-server-side-request-forgery` |
| 模板回显 / 表达式求值 | `ssti-methodology` / `ssti-server-side-template-injection` |
| XML 解析 / 文件导入 | `xxe-injection-methodology` / `xxe-xml-external-entity` |
| 越权 / 换 id / 对象引用 | 先 `idor-methodology`，深度 `idor-broken-object-authorization` |
| 金额 / 数量 / 状态机 / 领券 | `business-logic-attack` / `business-logic-vulnerabilities` |
| 并发窗口 / 资源竞争 | `race-condition-exploit` / `race-condition` |
| WAF 拦截 | 先 `waf-bypass-methodology`，深度 `waf-bypass-techniques` |
| 路径 / 文件读取 | `lfi-rfi-methodology` / `file-access-vuln` |
| 命令执行信号 | `command-injection-methodology` / `cmdi-command-injection` |
| 反序列化数据 / 组件 | `deserialization-methodology` / `deserialization-insecure` |
| GraphQL / 隐藏参数 | `graphql-and-hidden-parameters` |
| 401/403 打不动 | `401-403-bypass-techniques` |
| 拿到密钥/凭据要认定 | 走下方"认钥闸"，不单独报告 |
| 已确认漏洞、要落报告 | `report-format` |

## 二、证据契约（硬规则）

1. 扫描器结果、banner、路由名、报错、响应差异：只是**线索**，不是漏洞。
2. 每个候选必须带状态：`confirmed`（可复现且影响成立）/ `incomplete`（有信号未闭环）/ `negative`（已证伪）/ `blocked`（打不通，记录原因）。
3. **差分是硬证据**：本主体基线回包 vs 探针后回包。不给差分不下结论。
4. 只交 confirmed。incomplete 继续打；negative 记录后放弃；blocked 记录卡点换面。
5. **单假设**：一个假设打到有结论再开下一个。跨任务才兜底全矩阵。

## 三、力气分配（先打更容易高危的）

1. 未登录可读他人主体（未授权 / IDOR）
2. 认证接管（JWT / OAuth / 重置密码 / 会话）
3. 换 id / 对象越权
4. 有号写操作 / 业务逻辑
5. 四件套全硬：注入、SSRF、上传、RCE
6. XSS 与流程类收尾
7. 每类探针各一枪：报错、布尔、带外、时间盲——无回显不等于无洞

## 四、最小伤害协议（硬边界）

- 写操作：先加自己的 → 验证 → 删自己刚加的
- 不改 / 删他人已有对象；改密 / 改角色 / 改绑探过立刻改回，改不回停在回包
- 严禁调用登出 / 注销 / revoke 类接口
- 禁止 DoS：大流量、资源耗尽、并发爆破、慢速攻击、触发 OOM；有风险只写文字不发流量
- 禁批量、禁真资损
- CORS 类问题不作为漏洞提交

## 五、别停规则

403 / 请登录 / 空壳 / 缺参报错 / 打码，常是"闸只套一层"：换参、换口、换 header、换方法再打一枪再证伪。
单站类型矩阵过完仍无收获 → 记录 N/A 原因收工换面，不反复重打已证伪面。

## 六、收尾

命中 confirmed → 加载 `report-format` 按版式产出报告，不留半条链。

## 七、ARTEX 环境工具映射

- 技能调用：本平台内置 `Skill` 工具，名字即上方路由表中的 skill 名
- 读技能附带文件：Skill 加载后正文中的 `${SKILL_DIR}` 已替换为绝对路径，读 `references/`、`rules/` 时用 `${SKILL_DIR}/...` 拼接
- 子代理 / 多线程：用平台编排工具（spawn_task / worker），不要假设有独立 Agent 工具；能自己做的优先自己做
- 待办：用 TodoWrite 记录路线与假设
- 落地：过程证据（请求/响应/命令输出）用代码块沉淀，确认后写 finding + 报告文件
