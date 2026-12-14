# PIE 验收：经 MCP 驱动编辑器取读数

> **何时读本文**：需要**在编辑器里**跑验收命令（PIE 路线）时。
> **不读本文的场合**："要不要跑 PIE / 为什么必须跑"属执行哲学，住 [SKILL.md](../SKILL.md) 的「**验证与 PIE 边界**」节——本文件**只讲怎么跑**，不复制那条判据。
> **⚠ 前置硬约束**：除 `AutomationTest` 与 `CommandletTest` 外，**任何测试 MUST NOT 走无头**。本文是**唯一**的验收执行路线。

## 0. 这条链路长什么样

```
MCP 端点  http://127.0.0.1:8000/mcp   （编辑器启动时自带；GET 返回 405 = 在跑）

EditorAppToolset.StartPIE ── 起 PIE 会话
        ↓
SlateInspectorToolset.Observe(w1) ── 挂观察者（**必须**，见 §2①）
        ↓
SlateInspectorToolset.Click(tb3) ── 聚焦底栏命令框（**必须**，见 §2②）
        ↓
SlateInspectorToolset.FillForm ── 写命令文本
        ↓
SlateInspectorToolset.PressKey(Enter) ── 提交
        ↓
LogsToolset.GetLogEntries ── 收 [PASS]/[FAIL] 读数
        ↓
EditorAppToolset.StopPIE
```

**为什么不用别的通道**：编辑器 GUI 的 `py` 控制台靠 Slate 合成键盘输入，**自动补全弹窗会吞掉/改写逐字符输入**（历史实测：日志里出现 `Failed to resolve the Value for Make Instanced Struct` 而不是我们送的命令）；`ProgrammaticToolset` 的脚本沙箱**禁 `import unreal`**（只允许 `json/math/datetime/copy/re/time`）⇒ 它只能编排已注册工具，调不到引擎 API。**故"发控制台命令"只有底栏 `tb3` 这一条路。**

## 1. 先建立调用器

工具面是**三层**：`list_toolsets` → `describe_toolset` → `call_tool`。
**没有 `list_tools` 这个工具**（传它会得到 `Unknown tool list_tools`）。

`describe_toolset` 的返回是**转义嵌套 JSON**：外层 `result.content[0].text` 里又是一段 JSON 字符串，要**二次 parse** 才拿到 `tools[]`。

**入参口径因工具集而异**（混用只会拿到误导性报错）：

| 工具集 | 入参形态 | 传错的症状 |
|---|---|---|
| `editor_toolset.toolsets.object.ObjectTools` | **`refPath` 对象** `{"refPath":"/Game/A/B.B"}` | 类型不符 |
| `editor_toolset.toolsets.asset.AssetTools` | **纯字符串路径**（`asset_path` / `asset_paths` / `path`） | `input param "asset_path" is required … but is missing` |
| `SlateInspectorToolset` | 见 §2（`ref` / `fields` / `action`） | — |
## 2. 五条实测约束（MUST 守，每条都是踩出来的）

### ① MCP 会话**有状态**——Slate 观察者只在同一会话内有效 ★ 最大坑

**症状**：每轮新建会话去调 `Windows` / `Snapshot`，得到**空树**（`[]` 或 `""`），看起来像"工具坏了"。
**根因**：Slate 观察者（`observer_N`）注册在**会话级**上下文；换会话 = 观察者没了 = 快照无根。
**修法**：**把一轮里的所有调用塞进同一个 MCP 会话**——一次 `initialize` + `notifications/initialized`，之后连续 `tools/call`。别用"一次调用一个进程"的包装器。

```powershell
# 建立会话（一次），之后所有调用复用 $h
$Uri='http://127.0.0.1:8000/mcp'
$H=@{ 'Accept'='application/json, text/event-stream' }
$b=@{jsonrpc='2.0';id=1;method='initialize';params=@{protocolVersion='2024-11-05';capabilities=@{};clientInfo=@{name='dsh';version='1.0'}}}|ConvertTo-Json -Depth 10
$r=Invoke-WebRequest -Uri $Uri -Method Post -Body $b -ContentType 'application/json' -Headers $H -UseBasicParsing
$sid=$r.Headers['Mcp-Session-Id']; if($sid -is [array]){$sid=$sid[0]}
$h=$H.Clone(); $h['Mcp-Session-Id']=$sid
Invoke-WebRequest -Uri $Uri -Method Post -Body (@{jsonrpc='2.0';method='notifications/initialized'}|ConvertTo-Json -Depth 5) -ContentType 'application/json' -Headers $h -UseBasicParsing|Out-Null

function C([string]$ts,[string]$t,[hashtable]$a){
  $ca=@{tool_name=$t}; if($ts){$ca['toolset_name']=$ts}; if($a){$ca['arguments']=$a}
  $bb=@{jsonrpc='2.0';id=2;method='tools/call';params=@{name='call_tool';arguments=$ca}}|ConvertTo-Json -Depth 30
  $rr=Invoke-WebRequest -Uri $Uri -Method Post -Body $bb -ContentType 'application/json' -Headers $h -UseBasicParsing
  return (($rr.Content|ConvertFrom-Json).result.content[0].text)
}
```

### ② `FillForm` 前 MUST 先 `Click` 该 ref

**症状**：直接 `FillForm(tb3)` → `returnValue: false`（**静默失败，无报错**）。
**根因**：底栏命令框初始**未布局**（快照里可见 `pos=3988,2000` 越出窗口高 1392）⇒ 未获焦的控件写不进去。
**修法**：顺序 = `Observe → Click(tb3) → FillForm → PressKey(Enter)`。**且必查 `FillForm` 回执**（`-notmatch 'true'` 即抛）。

### ③ 绝不按 Escape

PIE 视口持有焦点时，Escape 会**停掉 PIE**（历史实测：`running true → false`）。想"去焦点"就 `Click` 输入框本体。

### ④ 每轮命令独占一个 PIE 会话

装置自带完整 setup/teardown，**旧的延时尾段会与新命令交错**（读数串台）。标准节奏 = `StopPIE → StartPIE → 跑一条命令 → 收日志 → StopPIE`。

### ⑤ 用 pwsh 7，不用 Windows PowerShell 5.1

历史的一次性调用器（`Saved/Mcp/call.ps1` 一类）用了 `[string]$Toolset = ''` 这类写法，**在 5.1 下直接语法报错**（`Unexpected token ')'`）。**一律 `pwsh`**。
## 3. 标准脚本骨架

```powershell
$A='EditorToolset.EditorAppToolset'
$S='SlateInspectorToolset.SlateInspectorToolset'
$L='EditorToolset.LogsToolset'
$PAT='\[PASS\]|\[FAIL\]|检查 |复现性摘要'   # 正则，按你的装置改

function Start-Pie {
  C $A 'StartPIE' @{options=@{bSimulate=$false;playMode='PlayMode_InViewPort';warmupSeconds=6}} | Out-Null
  Start-Sleep -Seconds 6      # warmup，别省
}
function Stop-Pie { C $A 'StopPIE' @{} | Out-Null; Start-Sleep -Seconds 4 }

function Round([string]$cmd,[string]$prefix,[int]$wait){
  Stop-Pie
  Start-Pie
  C $S 'Observe' @{ref='w1';maxDepth=40} | Out-Null   # ★ 会话内先 Observe
  Start-Sleep -Milliseconds 800
  C $S 'Click' @{ref='tb3'} | Out-Null                  # ★ 先 Click
  Start-Sleep -Milliseconds 400
  $f = C $S 'FillForm' @{fields=@(@{ref='tb3';value=$cmd;fieldType='textbox'})}
  if ($f -notmatch 'true') { throw "FillForm failed: $cmd" }   # ★ 必查回执
  Start-Sleep -Milliseconds 400
  C $S 'PressKey' @{key='Enter'} | Out-Null
  Start-Sleep -Seconds $wait
  (C $L 'GetLogEntries' @{category='';pattern=$PAT;maxEntries=0}) | Out-File -Encoding utf8 "$prefix.log"
  Stop-Pie
}

Round 'Tcs.Test.State.Run' 'r1-state-run' 10
Round 'Tcs.Test.State.Run' 'r2-state-run-repeat' 10   # 复现性要跑两轮
```

**`w1` = 顶层编辑器窗口的 ref**（`Windows -action list` 拿它，形如 `[{"index":0,"title":"<项目> - Unreal Editor"}]`）。`maxDepth` 给足（30–40），否则底栏控件不在树里。

## 4. 收读数：日志是**累积**的

`LogsToolset.GetLogEntries` 返回的是**当前进程日志的全量匹配**，**不是"自上次以来的增量"**。

⇒ 连跑多轮时，第 N 轮的日志**包含前 N−1 轮**。**按轮切分 MUST 自己做**：

```javascript
// 用"最长公共前缀"取本轮增量
function delta(prev, cur) {
  let i = 0;
  while (i < prev.length && i < cur.length && prev[i] === cur[i]) i++;
  return cur.slice(i);
}
```

**判据**：切分后用**行数 + 首尾检查号**自证（如"73 项、首个 0、末个 23、无缺号"）。
**只看总数会被累积骗到**——第 4 轮显示 125 项，实际本轮只有 15 项。

`maxEntries=0` = 不限条数（**别用默认值**，会被截断）。

## 5. 复现性判据：比**摘要行**，不比原始读数

**原始读数必然不同**，有两类天然差异（都不是回归）：

| 差异源 | 例子 | 判据 |
|---|---|---|
| **墙钟戳** | 每行前缀 `[2026.10.16-10.48.45:172]` | 忽略 |
| **进程级发号器计数** | `Source.Id=3 CascadeAnchor.Id=4` vs `10 / 11` | **判据是"互异"，不是定值** |

⇒ **唯一被引作复现性判据的量 = 装置自己打印的「复现性摘要」行**（形如 `[复现性摘要]|S4 …|S5 …|`），要求**逐字相同**。

**MUST NOT** 用日志哈希 / 字节数当复现性判据（含墙钟戳，必然不等）。
## 6. 排查表

| 症状 | 根因 | 修法 |
|---|---|---|
| `Windows` / `Snapshot` 返回空树 `[]` / `""` | 换了 MCP 会话，Slate 观察者丢了 | 同一会话内 `Observe` → `Snapshot`（§2①） |
| `FillForm` 返回 `false` | 控件未布局/未获焦 | 先 `Click(ref)`（§2②） |
| `FillForm` 返 true 但命令没效果 | 命令名写错 / 该命令是 `FAutoConsoleCommandWithWorldAndArgs` 一族（**必须有 PIE 世界**） | 核对命令名拼写；这类命令**本来就只能在 PIE 里跑**（无头下根本不存在，且无头已被禁止） |
| PIE 莫名停掉 | 中途按了 Escape | 别按（§2③） |
| 读数串台 / 检查号重复交错 | 上一轮的延时尾段还没跑完 | 每轮独占 PIE 会话（§2④） |
| `.ps1` 报 `Unexpected token ')'` | 用了 Windows PowerShell 5.1 | 换 `pwsh`（§2⑤） |
| `Unknown tool list_tools` | 工具名错 | 用 `describe_toolset` |
| 第 N 轮项数异常大 | 日志累积 | 按前缀差切分（§4） |
| 两轮原始读数不同 | 墙钟戳 / 进程级发号器 | 比摘要行（§5）；发号器判"互异" |

## 7. 边界（如实）

- **本文的 API 形态来自 2026-10-16 一次实测**（UE 5.8 + 本机 MCP 插件）。引擎/插件升级后 `ref` 编号（`w1` / `tb3`）与工具名可能变——**先 `Snapshot` 确认，别照抄 ref**。
- **`tb3` 是"底栏命令框"这一具体布局下的 ref**；关掉 Output Log 抽屉或换布局后编号会漂。判据 = 快照里位置在底栏的那个 `textbox`。
- **资产属性读写**（`ObjectTools.set_properties` / `AssetTools.save_assets`）是另一条面，本文只在 §1 提入参口径差异；具体做法见其工具集 `describe_toolset`。

## 8. 取证面与执行边界

### 执行边界（只放指针，条款本体住卡）

MCP 能直接改编辑器状态与**内容资产**——`.uasset` 是二进制、`git diff` 看不出内容变化、改错难回退。
⇒ **执行范围 = 用户明说的那件事**；范围外的操作**一律先问**，MUST NOT "顺便做了"。

> 条款本体 = 记忆卡 `MEM-20260922-04`。**此处不复制**（同一主题只允许一个载体）。

### 取证面分流（MCP 能力面的事实）

MCP 的覆盖是**资产与属性级**的。**验收设计阶段 MUST 先做这条分流**——读不到的判据当场改走别的面，别等执行时才发现无从取证。

| 判据类型 | MCP 可达？ | 走哪条路 |
|---|---|---|
| 资产存在 / 属性值 / 依赖与引用 | ✅ | `ObjectTools` / `AssetTools` |
| **数据校验**（`IsDataValid`） | ❌ **无入口** | ① 装置 C++ 断言；② **控制台 `py` 脚本**调 `EditorValidatorSubsystem`（该通道 `import unreal` **可用**，与 `ProgrammaticToolset` 的沙箱不同；需 `load_assets_for_validation=True`，且**一次只验一个资产**否则结果无法归因） |
| 编译 | ❌ | UBT（`unreal-cpp-compile`）——**编译不算测试**，不涉及 PIE |
| 自动化测试 | ❌ | `AutomationTestToolset`（存在，本项目未用）——按「验证与 PIE 边界」的**例外①**，这类可无头 |

**入参口径**见 §1 的表——两个工具集一个吃 `refPath` 对象、一个吃纯字符串路径，混用只会拿到**误导性**报错（"参数缺失"）。
