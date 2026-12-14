---
name: unreal-development-workflow
description: 实现、审查或验收 Unreal 玩法、系统、插件、编辑器工具或 UnrealSharp，判定 PIE、无头执行和宿主边界。Use when developing or reviewing Unreal features, assessing PIE acceptance, headless eligibility or reusable framework defaults.
---

# Unreal 开发与验收

当前用户指令优先于技能。UE 禁用 TDD，仅用户或项目明确要求时新增测试。UBT 构建和静态检查可独立执行。除 `AutomationTest` 和 `CommandletTest` 外，测试与验收在 PIE 进行。禁止用无头编辑器、`-game`、`-unattended`、`-nullrhi` 或 `-ExecCmds` 运行验收、探针、控制台命令、资产生成或预览。缺少证据写「PIE 未取」，附原因及人工核验点，验收保持未完成。

- 启动编辑器和允许的命令行编辑器用 `pwsh`，避免 MSYS 改写 PATH。取证、资产和复现见 [PIE 验收](references/pie-acceptance.md)。
- 可复用插件、框架默认值、宿主词汇及清理见 [边界审计](references/framework-boundary.md)。TCS 清理遵守项目 32 项禁删清单，清单缺失时保留相关内容并报告。
- 反射、跨模块链接、生命周期、内存与复制见 [引擎判据](references/engine-notes.md)。
- 操作细节按需查 `unreal-cpp-style`、`unreal-cpp-compile`、`unreal-gameplay-tags`、`unreal-state-tree`、`unrealsharp-agent-skill`。偏好与记忆写入按用户根规范。
