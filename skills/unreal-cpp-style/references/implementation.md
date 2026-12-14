# 实现与模块依赖

## 实现文件

`.cpp` 按函数平铺，以 300 行为拆分参考，按功能内聚决定边界。主文件 `<OriginalName>.cpp`，分文件 `<OriginalName>_<Feature>.cpp`，例如 `TcsAttributeDefinition_Editor.cpp`。每个实现文件沿用 [include 与排版约定](structure.md)。

静态常量在头文件声明，include 后定义。内部辅助函数置于其后的匿名 namespace，正式成员实现之前。内部符号名带文件或装置前缀，避免 unity 合并冲突。

Editor-only 声明、实现和 include 分别用 `#if WITH_EDITOR`。实现块前空一行，`#endif` 紧接最后一个函数的闭括号。

## 函数

Allman 大括号。短函数保持紧凑，复杂验证或写入前注明意图。无参或单个短参数与函数名同行，长参数或多个参数全部换行，续行多缩进一个 Tab，逗号分隔且无尾逗号。多行条件在 `&&` 或 `||` 后换行。

```cpp
namespace
{
	bool AttributeRangeIncludes(
		float Value,
		float MinValue,
		float MaxValue)
	{
		return Value >= MinValue &&
			Value <= MaxValue;
	}
}
```

## 数据验证与 Build.cs

`IsDataValid` 先接收父类结果。新增错误用 `Context.AddError` 并置 `Invalid`，新增警告用 `Context.AddWarning`，只将当时的 `Valid` 降为 `NotValidated`。上游未验证时，参见 [验证结果语义](../../unreal-development-workflow/references/engine-notes.md)。

`.Build.cs` 匹配模块现有风格，明确声明直接依赖，不写绝对 include 路径。
