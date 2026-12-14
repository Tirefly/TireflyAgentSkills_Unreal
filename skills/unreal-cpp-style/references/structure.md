# 模块、文件与布局

## 目录与命名

- 模块根仅平铺 `<模块名>.Build.cs` 和 `<模块名>Module.h/.cpp`，模块壳实现 `IModuleInterface` 与 `IMPLEMENT_MODULE`。公开声明进 `Public/<领域>/`，内部头和实现进 `Private/<领域>/`。领域用 PascalCase，两侧成对。
- 日志放 `Public/<模块名>LogChannel.h` 与 `Private/<模块名>LogChannel.cpp`，类别 `LogTcs<模块名>`。引用公开头以 Public 为根。
- 头和实现文件取主导类型去 A/U/F/T/I 前缀后的名字。U/I 接口同住一个头，如 `TcsAttributeProvider.h`。模块壳、日志通道与 Build.cs 沿用其命名。改名同步头、实现、生成头引用、所有 include 和文档路径，查旧名残留并做全量编译。

## 排版

版权声明与 `#pragma once`、include 间各空一行。头文件依次包含 Unreal 核心、父类与字段依赖、编辑器专用块和生成头。实现先包含自身头，再是本模块与外部依赖。Editor-only include 单独用 `#if WITH_EDITOR` 包裹。

同一函数或 region 内的独立小块、实现文件的函数之间空一行。相邻 region 空两行。顶级大段（include、枚举、结构、类、静态变量、匿名 namespace、成员实现开始）之间空三行。

## 头文件 region

`GENERATED_BODY()` 后空一行，用中文注释说明区域语义，然后是 region、空一行和访问域。每个 region 重述访问域，函数组和成员变量组即使同域也用独立声明分隔。

```cpp
// 主资产标识
#pragma region PrimaryDataAsset

public:
	// 提供资产管理器使用的标识
	virtual FPrimaryAssetId GetPrimaryAssetId() const override;

public:
	// 注册的主资产类型
	static const FPrimaryAssetType PrimaryAssetType;

#pragma endregion
```
