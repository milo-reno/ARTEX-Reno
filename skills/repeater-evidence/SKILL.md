---
name: repeater-evidence
description: 报告报文证据:请求/响应用代码块贴原文(v0.3.35 沙箱架构下 Repeater 页面不可达,不截图),页面截图另走 reporter 规则
---

# 报文证据呈现（v0.3.35 沙箱架构适配版）

## 为什么不能再用 Repeater 页面截图

v0.3.35 起 Worker/reporter 的 Bash 与浏览器都在独立沙箱容器执行：
- 沙箱被网络策略禁止访问主控管理口 `8787`（实测连接拒绝）
- 沙箱只挂载单个任务目录，读不到主控的 `jwt.key` / `data/.evidence_token`
- 主控容器已剥离 python3

因此原「登录请求重发页面截图」方案在当前架构下不可用。**不要尝试访问 `127.0.0.1:8787` 或 `172.30.0.1:8787`。**

## 当前做法

### 1. 报文证据用代码块（主路径）

从 finding 证据 / 任务流量记录取原始请求与响应，按以下格式贴进报告：

````markdown
```http
GET /api/user?id=2 HTTP/1.1
Host: demo.example.com
Cookie: session=eyJ...; uid=10011
Accept: application/json

```
```http
HTTP/1.1 200 OK
Content-Type: application/json

{"code":0,"data":{"id":2,"phone":"13900139000","idcard":"..."}}
```
````

规则：
- 请求保留完整请求行、Host、全部关键头（**Cookie/token 写实值**）、空行、body
- 响应保留状态行、关键头、关键 body（敏感字段原样，不打码）
- 不省略、不美化、不编造；拿不到响应就只贴请求并注明"未取到响应"

### 2. 目标页面截图保留

复现步骤中真实出现且仍可访问的 HTTP 页面，仍用浏览器截图：
`findings/screenshots/finding-<id>-step-<n>.png`，报告用相对路径引用。

### 3. 需要真实 Burp 界面图

加载 `burp-screenshot` skill，把请求/响应原文落 `evidence/`，交人工在 Kali+Burp 环境补图。

## 验收（缺一不可）

- 请求行 + Host 完整
- Cookie / token / 敏感字段**实值可见**
- 响应状态码 + 关键响应体可见
- 全程不伪造：不手绘报文、不生成假界面、不把描述冒充证据
