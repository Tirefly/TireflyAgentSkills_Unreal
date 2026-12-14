---
name: unrealsharp-agent-skill
description: UE 5.6–5.8 UnrealSharp 的 C#、UE 接口、蓝图子类、托管类、反射、glue、热重载、构建、启动和调试。Use when authoring UnrealSharp C# or diagnosing UHT bindings, generated.cs, LoadOrder.json, CS0759, CS8795, US0012, SKEL_, managed breakpoints or startup hangs.
---

# UnrealSharp

工程路径相对当前工作区。优先核对本地 `Plugins/UnrealSharp` 和配置，缺源码时参考 [版本基准](README.md) 与 [官方入口](references/06-official-links-and-local-entrypoints.md)。

- 改 C# 前核对 UE 反射暴露和实际生成成员。接口、UClass、UProperty、UFunction、字段名、事件与元数据查 [声明规则和 Analyzer](references/03-csharp-authoring-patterns.md)。手写源文件可在技能仓根用 静态检查（仓根 `scripts/ue_contracts.py`） 的 `lint` 检查。
- [目录与产物](references/01-overview-and-layout.md) 用于确定修改位置。不要编辑 `Intermediate/UnrealSharp` 生成物。建项目或插件用 [编辑器向导或 GenerateProject](references/04-project-and-plugin-creation.md)。
- [构建与热重载](references/02-build-generation-and-hot-reload.md) 处理 UHT、Automation 和 LoadOrder。[故障诊断](references/05-troubleshooting-and-diagnostics.md) 从原始声明追到生成工程和托管产物。先复现受影响模块。
- 日常迭代优先热重载，断点、Release 优化和 IDE 配置见 [调试](references/07-debugging-and-ide-workflow.md)。
