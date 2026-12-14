# 反射声明与命名

## 注释

用中文解释意图。简单用 `//`，多行约束或示例用 `/** */`。类、结构、枚举、委托、成员和函数保留必要注释。超过两个参数时逐一说明参数，有返回值时注明含义。注释紧邻反射宏，宏后接声明。

## 枚举

反射枚举用 `UENUM(BlueprintType)`、`enum class` 和显式 `uint8`。值前缀取枚举名大写缩写加下划线（`ETcsAttributeRangeType` 用 `ART_`），保留显式整数和同一行的显示名与提示。说明放枚举外，值上方的行注释可能与 UHT 生成的 ToolTip 冲突（2026-09-16 实证）。沿用局部对齐。

```cpp
// 属性范围模式
UENUM(BlueprintType)
enum class ETcsAttributeRangeType : uint8
{
	ART_None = 0 UMETA(DisplayName = "无", ToolTip = "不限制属性值范围"),
	ART_Static = 1 UMETA(DisplayName = "静态", ToolTip = "使用恒定限值"),
};
```

## 类与领域命名

遵循 UE 前缀和模块名，反射结构默认 `USTRUCT(BlueprintType)`，跨模块按需加模块 API。`GENERATED_BODY()` 是类或结构左大括号后的第一段。覆写保留 `virtual` 与 `override`。属性和函数用 PascalCase，布尔值加 `b`，FName 用 `NAME_None`，浮点默认用 `0.f` 等形式。

TCS 策略族遵循 `runtime-module-file-layout`。族基类保留 `TcsAttribute<族名>` 描述性全名，具体文件与类型统一用 `TcsAttr<族缩写>_<策略名>`，如 `TcsAttrModOpEvaluator_Constant.h` 声明 `UTcsAttrModOpEvaluator_Constant`。缩写全族一致、可辨职责。Payload、Context 与枚举可用更短的域缩写，如 `FTcsAttrOpPayload_Constant` 和 `ETcsAttrOpSource_StateParam`（`AOSSP_`）。

## 属性与函数

`UPROPERTY` 的 Category 与 region 语义对齐，允许友好名、别名或子分类。蓝图可调用 `UFUNCTION` 用 `Module|Sub|Feature`。非 Meta 说明符在前，过长时续行加一个 Tab。Meta 整体过长也换行加一个 Tab，子项续行加两个 Tab。Blueprint 或 UnrealSharp 消费的 API 核实反射可见性与绑定产物。

```cpp
UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Min Value",
	Meta = (EditCondition = "MinValueType == ETcsAttributeRangeType::ART_Dynamic", EditConditionHides,
		GetOptions = "GetOtherAttributeDefIds"))
FName MinValueAttribute = NAME_None;
```
