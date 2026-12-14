# PIE 验收与复现

适用范围见 [工作流](../SKILL.md)。以下为 2026-10-16 的 UE 5.8 本机 MCP 记录，工具名和控件引用随版本与布局变化。编辑器状态和二进制资产仅按明示范围操作，范围外先确认（MEM-20260922-04）。不要停掉用户已有的 PIE 或覆盖资产来为验收腾位置。

## 取证渠道

- 本机插件示例端点 `http://127.0.0.1:8000/mcp`。用 `list_toolsets` 和 `describe_toolset` 确认 `call_tool` 形态。描述的 `result.content[0].text` 可能需再次解析为 JSON。
- 资产存在、属性、依赖用 ObjectTools（`{"refPath":"/Game/A/B.B"}`）或 AssetTools（字符串 `asset_path`、`asset_paths`、`path`，具体以工具声明为准）。
- `IsDataValid` 用 C++ 装置断言或编辑器控制台 `py` 调 `EditorValidatorSubsystem`，`load_assets_for_validation=True`，一次验一个资产。上述版本的 ProgrammaticToolset 不能 `import unreal`。资产属性读取不证明校验已通过。

## 每轮取证

用 pwsh 7。一次命令独占一次 PIE，在同一个 MCP 会话内保持观察者，避免延时输出交错。完成或中断后只清理本次启动的会话。

1. EditorAppToolset.StartPIE（实测 `PlayMode_InViewPort`，预热约 6 秒）。确认世界已就绪。
2. SlateInspectorToolset 中用 Windows、Observe、Snapshot 确认窗口与底栏 textbox。空树时先核对会话是否改变、观察深度是否足够（实测 30–40）。不要复用旧的 `w1` 或 `tb3` 编号。
3. Click 聚焦后 FillForm，核对实际返回值和命令文本，再 PressKey(Enter)。自动补全可能吞掉逐字符输入。Escape 会停 PIE。没有输出时查命令拼写与世界条件，`FAutoConsoleCommandWithWorldAndArgs` 依赖 PIE 世界。
4. 等待装置结束，从 LogsToolset.GetLogEntries 收取检查项、`[PASS]`、`[FAIL]` 和复现性摘要，`maxEntries=0` 避免截断，最后 StopPIE。

## 日志与复现

本机工具返回进程累积日志。用相同过滤条件，在执行前、第一轮后、第二轮后分别保存 UTF-8 纯文本（一条记录一行）。从技能仓根运行 日志比较器（仓根 `scripts/ue_contracts.py`） `python -B -X utf8 scripts/ue_contracts.py pie before.log first.log repeat.log`。它只核对日志增量和装置 `[复现性摘要]`。另核验首尾检查号、项数、缺号及完整失败输出。墙钟戳可变，进程发号器判互异。

TCS 常规 `Tcs.Test.<域>` 保持无预期错误输出。故意触发 ensure、Error 或 Warning 的拒绝面检查单列可选 `Tcs.Test.<域>.Reject`，屏显说明红字预期（2026-09-16 / 21）。ensure 默认每站点每进程只报告一次，重跑静默不代表修复。诊断参考 `core.ResetEnsureState`、`core.EnsureBreakEnabled`、`core.EnsuresAreErrors`。
