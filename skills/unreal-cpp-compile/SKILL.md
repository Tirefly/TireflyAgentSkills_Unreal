---
name: unreal-cpp-compile
description: 判定 Unreal C++ 工程或 EngineAssociation、定位 UBT、刷新项目文件、编译 Game 或 Editor、重建与排障。Use when resolving an Unreal Engine install or building C++ targets with UnrealBuildTool.
---

# Unreal C++ 构建

按需查看 [项目与 GUID](references/01-project-detection.md)、[目标和配置](references/02-compile-environment.md)、[执行及故障](references/03-compile-commands.md)。托管构建查 `unrealsharp-agent-skill`。

从技能源仓根（解析 junction 目标后上溯两级）运行 只读计划器（仓根 `scripts/ue_contracts.py`），例如 `python -B -X utf8 scripts/ue_contracts.py plan Game.uproject --target Editor --change added`。按本次实际改动选择参数，见 `plan --help`。用户未指定目标时先确认。计划只输出参数数组，编译结果以实际输出与退出码为准，清理须另获授权。
