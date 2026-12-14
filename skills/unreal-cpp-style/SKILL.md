---
name: unreal-cpp-style
description: 创建、修改、审查或格式化 Unreal C++ 头文件、实现、反射宏和 Build.cs 时使用。Use when writing, reviewing or formatting Unreal Engine C++, reflection declarations and module definitions.
---

# Unreal C++ 风格

遵循 UE 约定，匹配已有局部风格，避免无关重排。符号默认 ASCII，按行为命名，`Resolve` 遵守用户根规范。用中文解释意图、约束及 API 行为。

- 目录、文件名、include、空行和访问域见 [组织](references/structure.md)。
- 枚举、策略族、反射声明、注释和元数据见 [反射](references/reflection.md)。
- 实现拆分、函数布局、Editor-only、验证及 Build.cs 见 [实现](references/implementation.md)。

在技能仓根对已选文件运行 静态检查（仓根 `scripts/ue_contracts.py`），例如 `python -B -X utf8 scripts/ue_contracts.py lint Unit.h Unit.cpp Unit.Build.cs`。覆盖编码、缩进和部分头文件约束。按行检查，字符串和注释需复核，反射语义交 UHT 验证。
