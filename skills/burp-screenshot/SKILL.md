---
name: burp-screenshot
description: |
  给 SRC/渗透报告附 Burp 截图的固定流程。当用户说「给截图」「附 burp 截图」「报告附图」「补截图」「截图进报告」时加载本流程。
  覆盖：Burp 实例动态发现（DISPLAY/代理端口/启动向导/无窗口重启）、Kali 内经代理重放请求、
  **Intercept 面板截图法（列表选行不可靠时的首选）**、HTTP history 列表操作（含实测不可靠结论）、
  浏览器弹窗（XSS alert）截图的 Windows 全屏兜底、读图验收（必须看到敏感字段）、插图进 md 报告（防误插接口清单）、可选转 Word。含已踩过的坑。
---

> **ARTEX 环境说明**：本流程依赖 Kali WSL + Burp GUI，**ARTEX 容器内无法执行**。
> 本 skill 用于人工补图：当 reporter 的方案 A（请求重发页面截图）失败时，由人在自己的
> Kali+Burp 环境按本流程补图，再放回任务的 `findings/screenshots/` 目录。
> ARTEX 内的 agent 不要尝试执行本文件中的 wsl/Burp 命令，只按其中「读图验收」「插图进报告」的标准执行。

# 报告附 Burp 截图流程（2026-11-17 实测 + 2026-11-17 二次/三次验证修正）

## 0. 前置检查（动态发现，别写死）

**坑：`pgrep -f burpsuite.jar` 会匹配执行命令本身；`pkill -f` 会自杀。** 用：

```bash
MSYS_NO_PATHCONV=1 wsl -d kali-linux -- bash -c '
pgrep -a java | grep -i burp
PID=$(pgrep -a java | grep -i burp | awk "{print \$1}" | head -1); echo PID=$PID
tr "\0" "\n" < /proc/$PID/environ | grep -E "DISPLAY=|WAYLAND_DISPLAY="
ss -tlnp 2>/dev/null | grep java
which xdotool import
'
```

- **DISPLAY 不固定**：实测见过 `:99` 和 `:0` 两种（取决于 Burp 启动时的会话）。一律从 `/proc/$PID/environ` 读取。
- **DISPLAY 读到了但无窗口 = 要重启到 `:0`**（2026-11-17 新踩）：曾遇 Burp 进程 `DISPLAY=:99` 存活、代理 8080 正常、但 `xwininfo -root -children` 里**没有 Burp 窗口**（`:99` 无对应显示）。处置：
  ```bash
  pkill -f burpsuite; sleep 2
  DISPLAY=:0 nohup burpsuite --suppress-jre-check --disable-check-for-updates-dialog --use-defaults > /tmp/burp_restart.log 2>&1 &
  sleep 45-90   # Burp 2026 启动慢，45 秒出窗口，主窗口标题含 "Temporary Project"
  xdotool search --name "Burp" getwindowname %@
  ```
  主窗口标题形如 `Burp Suite Community Edition v2026.8 - Temporary Project`，窗口尺寸 1600x900。
- **代理端口不固定**：实测见过 `8080` 和 `39999`。`ss` 里 java 的监听端口逐个试：
  - `curl -x http://127.0.0.1:<port> -sk https://<目标>/<任意路径> -o /dev/null -w "%{http_code}"`。
  - 返回目标真实状态码（200/403 等）= 代理；返回 **204 空**、连接拒绝 = 不是代理（Burp 内部/MCP 端口）。
- **Burp 卡在向导**：`xwininfo -root -tree | grep -i burp` 看窗口。`"Delete old temporary files?"` 点 **Leave**（别点 Delete）；Welcome 页点 **Next**（右下 ~(869,587) 相对窗口）→ 配置页 **Start Burp** → 等 20–30 秒。

## 1. 会话/凭据准备（报告涉及登录态时）

1. **先验旧会话**：拿报告里的 Cookie/token 打一个登录后只读接口。`error.nologin` / 401 / `EC-000006` → 过期，重登。
2. **重新登录**（按报告账号体系）：
   - 邮箱验证码类：触发发码 → 临时邮箱（mail.tm）取码 → 换新 Cookie。mail.tm 轮询间隔 ≥30–60 秒，否则 429。
   - 验证码不足 6 位先按原值试，失败再补零。
3. 新会话存 `{dig}/{host}/sessions_repro.json`。
4. **陷阱**：同账号重复调发 token 接口会使旧 token 失效——重放要用"同一轮新签发"的 token。

## 2. 经 Burp 代理重放请求

**必须在 Kali 内执行**（Windows 侧连不到 WSL 的 127.0.0.1:代理端口）：

```bash
MSYS_NO_PATHCONV=1 wsl -d kali-linux -- bash <<'EOS'
curl -x http://127.0.0.1:8080 -sk -m 25 -o /dev/null -w "HTTP %{http_code} len=%{size_download}\n" \
  "https://target/path" \
  -H "Cookie: JSESSIONID=..." -H "Content-Type: application/json" --data "{\"k\":\"v\"}"
EOS
```

- 一条复现步骤一条请求；越权类要发"攻击请求 + 受害方确认请求（受害方会话）"，必要时加"改回"请求。
- 每条先确认状态码与关键字段，响应不对不截。
- **批量/多次重放用 heredoc + `"$@"` 传参，禁止 eval**（2026-11-17 新踩，见 §7）。

## 2.5 Intercept 面板截图法（★列表选行不可靠时的首选，2026-11-17 实战主力）

> 本文 §3 的 HTTP history 列表选行在 WSLg 下**极不稳定**（坐标漂移、键盘/搜索过滤失灵，见 §3.2 实测记录）。
> 需要"请求行 + 完整 URL + 请求体"证据时，**优先用 Proxy → Intercept 面板截图**，不依赖列表。

### 操作流程（每个请求一次循环）

```bash
MSYS_NO_PATHCONV=1 wsl -d kali-linux -- bash <<'EOS'
export DISPLAY=:0; WID=0x8000f2
xdotool windowactivate $WID; sleep 1
# 切 Intercept 子标签（1600x900 窗口坐标）
xdotool mousemove --window $WID 57 95 click 1; sleep 1
# 确保 Intercept 关闭（开关按钮 111,145；按两次即"开→关"归位）
xdotool mousemove --window $WID 111 145 click 1; sleep 1
xdotool mousemove --window $WID 111 145 click 1; sleep 1

B="https://target"
shoot() {
  local name="$1"; shift
  xdotool mousemove --window $WID 111 145 click 1; sleep 1.2   # Intercept on
  ( curl -x http://127.0.0.1:8080 -sk -m 25 -o /dev/null "$@" >/dev/null 2>&1 & )  # 后台发，挂起等拦截
  sleep 2.5
  import -window $WID /tmp/w_$name.png                        # 截图（此时请求被拦，面板可见）
  xdotool mousemove --window $WID 307 145 click 1; sleep 1.2   # Forward
  xdotool mousemove --window $WID 111 145 click 1; sleep 1     # Intercept off
}
shoot s1 "$B/path1" -X POST -H "Content-Type: application/json" -d '{"k":"v"}'
shoot s2 "$B/path2?x=1"
shoot s3 "$B/path3?y=2" -X DELETE
EOS
```

- **坐标**（1600x900 主窗口）：Intercept 子标签 `(57,95)`、开关按钮 `(111,145)`、Forward `(307,145)`。
- **截图含**：拦截列表行（Method + 完整 URL + Time）、Request Pretty 面板（请求行、Host、完整头、**body**）、Inspector 右侧 `Request cookies: 0`（匿名证据）。
- **Forward 后请求才真正发出**；响应体在 history 里，Intercept 截图不含响应。
- **multipart / 二进制 body 可读**（2026-11-17 实测）：`-F "uploadImg=@/tmp/x.Html;filename=x.Html;type=text/html"` 的 multipart 在 Pretty 视图显示 boundary、Content-Disposition、body 原文；**UTF-16 文件 body 会被 Burp 自动解码成可读文本**（BOM 文件也能看到 `alert(document.domain)`）。
- 适用：POST/PUT/DELETE 的 body 证据、multipart 上传、匿名（0 cookies）证明。
- 不适用：需要响应体证据 → 用 §3 history（或配合 curl 响应 + 另图）。

## 3. HTTP history 定位与截图（响应体证据 / 非交互兜底）

### 3.1 进 Proxy → HTTP history

```bash
export DISPLAY=<实测值>
WID=$(xwininfo -root -tree | grep -i "Temporary Project" | head -1 | awk '{print $1}')
xdotool windowactivate $WID
xdotool mousemove --window $WID 188 57 click 1    # 顶部 "Proxy"（Target 在 128，别点错）
sleep 1
xdotool mousemove --window $WID 143 95 click 1    # "HTTP history" 子标签
sleep 1
```

### 3.2 选中目标请求行（**实测极不稳定，优先 §2.5 或 §3.2.1**）

**2026-11-17 实测结论（22 条请求、多轮尝试）**：
- **点击行坐标漂移**：行高实测约 **19px**（不是 24px）；同一次会话内点 y=183 命中 #1、点 207 命中 #2、点 231 命中 #4（跳过 #3）、点 371 命中 #11、点 395 命中 #12——**偏移 0~27px 不固定，无法用公式修正**。原因：列表行数变化/自动滚动时，点击瞬间的行位置与截图时的视觉位置不一致。
- **End / Up / Down 键盘导航**：常失效（点击后焦点落在 Request/Response 面板，不在列表）；Ctrl+R 发 Repeater、右键菜单（click 3 / Shift+F10）、列表搜索框输入**全部无效**。
- **建议**：只读响应体用 §3.2.1；只要请求用 §2.5。

### 3.2.1 history 截图法（请求+响应同屏，2026-11-17 验证可行）

> 需要"请求 + 服务端响应"同屏证据（写接口、上传类）时用这套，比 §2.5 多响应面板。

**前提**：先清空 history（重启 Burp 或新临时项目），避免第三方流量混入列表（曾出现无关域名的捐赠公示页请求）。

**每步流程**（列表行数会变，**必须每步读图验证**）：

```bash
MSYS_NO_PATHCONV=1 wsl -d kali-linux -- bash <<'EOS'
export DISPLAY=:0; WID=<主窗口ID>
B="https://target"
step() { # $1=name $2...
  local name="$1"; shift
  curl -x http://127.0.0.1:8080 -sk -m 25 -o /dev/null "$@" >/dev/null 2>&1
  sleep 2                       # 等列表刷新
  xdotool mousemove --window $WID 600 300
  for i in 1 2 3; do xdotool click 5; sleep 0.2; done   # 列表滚到底
  sleep 0.8
  xdotool mousemove --window $WID 600 400 click 1; sleep 1.1  # 点最底行（y≈400 是滚到底后最后一行附近）
  import -window $WID /tmp/h_$name.png
}
step s1 "$B/path1" -X POST -H "Content-Type: application/json" -d '{"k":"v"}'
EOS
```

- **点 y≈400**（滚到底后最底行位置）；**每张必须 Read 验证** Request 面板的 URL 是否等于目标——错了调 y±20 重截，或补发一条同请求再点。
- **行数增长时点击会错位**：连发多条后旧的 y 值失效，**别批量盲点**；一条一验。
- **响应体就是证据**：`{"code":"ACK","data":1}`、上传返回的 URL、NACK 业务拒绝等，都在 Response 面板可见。
- **命名按实际内容而非步骤号**：截图可能错位一格，用 Read 确认内容后按内容命名（如 `hist_sN` 与步骤对齐），避免报告图文错位。
- **app/add 重复 appId 会返回 SPA 首页（5519B HTML）**：说明参数被业务拒（appId 已存在），换新 appId 重发才是成功样本。

### 3.3 让关键字段出现在响应视口

```bash
xdotool mousemove --window $WID 900 700 click 1   # 点响应面板
xdotool click 5; xdotool click 5; xdotool click 5  # 滚轮向下（比 PageDown 可靠）
```

- 关键字段常在 JSON 中部：从顶部往下滚 **3–6 格滚轮**，每滚一次截图确认。
- 滚轮步进实测约 2-3 行/格，roles 数组长的对象需要 20+ 格；**逐格截图确认**别一次性滚太多。
- 字段必须**完整**出现在视口（哈希整串、身份证号、改名后的值、phone 全 11 位）。

### 3.4 截屏

```bash
import -window $WID /tmp/shot.png    # 单窗口截图，指定主窗口 ID
cp /tmp/shot.png "/mnt/d/SRC挖洞/{任务}_SRC挖洞/报告/截图/{host}_burp_{n}_{描述}.png"
```

- **`import -window root` 在 `:0` 会失败/空白**（`missing an image filename`）；**一律截主窗口 ID**。
- **必须 Read 图片验收**：请求行、Cookie/token、关键敏感字段都在图里；不合格继续滚/重截。

## 3.5 浏览器弹窗（XSS alert）截图（2026-11-17 新增）

> 场景：存储型 XSS 报告需要"浏览器打开弹出 alert"的视觉证据。

1. Playwright MCP `browser_navigate` 打开 XSS URL → 工具返回 `Modal state - ["alert" dialog with message "1"]`（**dialog 文本本身即证据**）。
2. **坑**：`browser_take_screenshot` 在 modal 打开时直接报错 `does not handle the modal state`——**截不到弹窗**。
3. **兜底：Windows 层全屏截图**（Playwright 浏览器是有窗口的 headed 模式，原生弹窗渲染在桌面上）：
   ```powershell
   powershell -NoProfile -Command "
   Add-Type -AssemblyName System.Windows.Forms,System.Drawing
   \$vs = [System.Windows.Forms.SystemInformation]::VirtualScreen
   \$bmp = New-Object System.Drawing.Bitmap(\$vs.Width, \$vs.Height)
   \$g = [System.Drawing.Graphics]::FromImage(\$bmp)
   \$g.CopyFromScreen(\$vs.Left, \$vs.Top, 0, 0, \$bmp.Size)
   \$bmp.Save('D:\...\报告\截图\_desktop.png')
   "
   ```
4. **裁剪浏览器区域**（本机 VirtualScreen 4480x1080，浏览器占左 ~1660px）：
   ```bash
   MSYS_NO_PATHCONV=1 wsl -d kali-linux -- bash -c 'cd /mnt/d/.../报告/截图 && convert _desktop.png -crop 1660x1080+0+0 +repage out.png'
   ```
   - **坑**：先裁 1150 宽弹窗右半被切（弹窗标题/确定按钮丢失）；按实际窗口宽度（1660）裁才完整。
   - 读图验收：地址栏 URL + 弹窗标题（`<域名> 显示`）+ 弹窗内容 + 确定按钮 必须全可见。
5. 截图后 `browser_handle_dialog` 接受（或关闭标签），避免弹窗挂死后续操作。
6. 插图：放在对应步骤（GET 回读那条）的 Burp 图**之后**，图注写明"浏览器打开该地址的实际效果（原生 alert 弹窗，标题为 <域名> 显示、内容为 <消息>）"。
7. Chrome 顶部的 "--disable-blink-features=AutomationControlled 不受支持" 警告条可保留（真实浏览器执行的旁证）；嫌碍事可裁掉顶部 ~100px。

## 4. 插图进报告

1. 复制到 `报告/截图/{host}_burp_{sN}_{描述}.png`（多步骤报告用 `s1..sN` 编号与步骤序号对齐）。
2. 需要"每步图嵌在该步下方"时，用「复现步骤包后的 `＃`」作锚点插入：

```markdown
N、步骤描述
POST /path HTTP/1.1
...
＃
Burp Intercept 捕获：……（点名字段与值）

![Burp 复现截图](截图/{host}_burp_sN_xxx.png)
＃
```

- **坑：正则 `^(\d)、` 会误匹配「涉及接口清单」的编号**（清单也是 1、2、3…），把图插到清单后面（2026-11-17 踩了 2 次）。修正：
  - 插入前先 `t.split("复现步骤：")`，**只在后半段做分步插图**；
  - 或插入后检查「接口清单」与「复现步骤」之间是否出现 `![`，有则删掉误插块。
- 图数按证据链：至少"攻击成功"一条；多步骤报告每步一张。
- 报告 Cookie/token 与截图不一致时，把报告示例值同步成截图里的值（含 body 里的 id/参数）。
- 收尾 CRLF：

```bash
python -c "import io;p=r'...md';d=io.open(p,'rb').read().replace(b'\r\n',b'\n').replace(b'\n',b'\r\n');io.open(p,'wb').write(d)"
```

## 5. 可选：转 Word

```bash
cd "D:/SRC挖洞/{任务}_SRC挖洞"
python -I tools/md2docx.py "报告/{报告名}.md"
```

- 通用脚本在 `D:/SRC挖洞/华中师范大学_SRC挖洞/tools/md2docx.py`（其他任务夹没有就 `cp` 过来）：A4、标题居中、等级红色、HTTP 包 Consolas 等宽+灰底、按 `截图/` 相对路径嵌图。
- 校验（python-docx）：`len(d.paragraphs)`、`len(d.inline_shapes)`＝图数、关键字段（PII 值/接口路径/等级）都在、每张图 `width.cm` 约 16.2。
- docx 被 Word 占用报 `PermissionError`：另存 `_v2.docx`。

## 6. 硬规则

- 截图只承载**已确认的复现请求**（成功响应），不截半截/失败/扫描器噪声。
- 截图里的 PII 是证据所需的最小样本（1 条），不整页列表、不多条批量。
- 测试数据可回滚：越权写入后立即改回，并在报告说明。
- 证据原件留 `证据/{host}/`，报告目录只放 `报告/截图/` 副本。
- 全流程只做报告追加，不改挖洞结论。

## 7. 已踩坑速查

| 坑 | 正确做法 |
|----|----------|
| `pgrep -f burpsuite.jar` 匹配命令自身 | `pgrep -a java \| grep -i burp` |
| `pkill -f "import -window"` 自杀 | 别用 pkill -f；用精确 PID 或 `pkill -x import` |
| DISPLAY 写死 :99 | 从 `/proc/$PID/environ` 读 |
| **DISPLAY=:99 有进程但无窗口** | `pkill -f burpsuite` → `DISPLAY=:0 nohup burpsuite ... &` → 等 45-90s |
| 代理端口写死 8080 | `ss -tlnp \| grep java` 找，curl 验证真实状态码；204 空不是代理 |
| Burp 卡向导/临时文件对话框 | xwininfo 查窗口，点 Leave/Next/Start Burp（相对窗口坐标） |
| **history 列表点行坐标漂移 / End+Up 失效 / 搜索框输入不进 / Ctrl+R 无效 / 右键无菜单** | 只要请求用 §2.5 Intercept；要请求+响应用 §3.2.1（发一条→滚到底→点 y≈400→**每张 Read 验证 URL**） |
| **列表行数增长后旧 y 值点错行** | 一条一验，别批量盲点；错了调 y±20 或补发请求再点 |
| **history 混入第三方流量（无关域名）** | 重启 Burp/新临时项目清空 history 后再截 |
| **`eval` 嵌套引号导致 curl 静默失败（截图全空白）** | 批量截图用 heredoc 传脚本 + `"$@"` 传参，绝不 eval |
| `import -window root` 在 :0 失败 | `import -window <主窗口ID>` |
| Proxy 标签点成 Target | 标签栏顺序 Dashboard/Target/Proxy，Proxy x≈188（1600 宽） |
| **Playwright screenshot 在 alert modal 下报错** | Windows PowerShell 全屏截图 + `convert -crop <实际窗宽>x<高>+0+0` 裁剪 |
| **裁剪宽度估小，弹窗右半被切** | 按 VirtualScreen 实测窗宽裁（本机 1660x1080），裁后 Read 验收弹窗四要素 |
| **正则 `^(\d)、` 插图误命中「涉及接口清单」编号** | 只在 `复现步骤：` 之后插；插完 grep 检查清单区有无 `![` |
| PageDown 不滚动 | 鼠标滚轮 `xdotool click 5`（约 2-3 行/格，长对象逐格确认） |
| Windows curl 连不到 8080 | 一律 Kali 内 curl |
| 重复登录使旧 token 失效 | 重放用同一轮新签发的 token |
| mail.tm 429 | 轮询间隔 30–60s |
| docx 被 Word 占用 | 另存 `_v2.docx` |
