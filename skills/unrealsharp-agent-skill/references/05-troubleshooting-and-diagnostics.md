# Troubleshooting And Diagnostics

## 目录

- 第一层判断：环境还是声明/生成问题
- 启动卡住的标准排查法
- 先看哪些文件
- 先跑哪些命令
- 常见案例
- 哪些日志是非阻塞的

> 路径一律按“相对当前工作区”解析。

## 第一层判断：环境还是声明/生成问题

如果现象是：

- C++ 编译成功
- UnrealEditor 启动过程中卡住
- 弹出 `dotnet task failed`，或弹出 UnrealSharp 自己的错误对话框

优先怀疑：

- UnrealSharp 的 glue 生成或 glue 工程编译失败
- **或者 SDK 环境没被识别到**

而不是：

- 原生 C++ 链接器错误
- 缺少 Visual Studio workload 本身

原因是编辑器在这个阶段会额外执行托管链路。启动路径在 `Plugins/UnrealSharp/Source/UnrealSharpCore/Private/UnrealSharpCore.cpp`：

```cpp
void FUnrealSharpCoreModule::StartupModule()
{
#if WITH_EDITOR
	if (!UnrealSharp::DotNetUtilities::VerifyCSharpEnvironment() || !UnrealSharp::DotNetUtilities::BuildUserSolution())
	{
		StartupModule();
		return;
	}
#endif

	if (!DotNetRuntimeHost.InitializeManagedRuntime())
	{
		return;
	}

	UCSManager::Get().Initialize();
}
```

关键入口：

- `Plugins/UnrealSharp/Source/UnrealSharpUtilities/Private/CSBuildUtilties.cpp`
- `Plugins/UnrealSharp/Build/Scripts/BuildCommands/BuildEmitLoadOrder.cs`

## 启动卡住的标准排查法

推荐顺序：

1. 先看**有没有错误对话框**，读它的原文。UnrealSharp 的 SDK 检测失败与 bindings 缺失都有明确文案（见下文“案例 3”）。
2. 从报错里提取具体 `*.generated.cs` 文件和行号。
3. 反查对应的原始 C++ 声明。
4. 单独编译受影响的 glue 工程。
5. 如有必要，再手工执行 `BuildEmitLoadOrder`。

不要一开始就：

- 全量清库
- 重装整个 IDE
- 修改生成物本身

### 一个已知的放大器：启动失败会递归

`UnrealSharpCore::StartupModule` 在失败分支里**再次调用自己**且没有重入保护：

```cpp
if (!UnrealSharp::DotNetUtilities::VerifyCSharpEnvironment() || !UnrealSharp::DotNetUtilities::BuildUserSolution())
{
    StartupModule();
    return;
}
```

`UCSManager::bHasInitialized` 存在但在这个路径上没被检查。所以“SDK 未找到 → 弹框 → 递归”会让启动看起来像卡死或刷屏，而不是干脆报错退出。排查时先看日志里同一段是否在重复出现。

## 先看哪些文件

对于生成错误，最常见的三类文件：

- 原始反射声明：`Source/.../*.h`
- 生成结果：`Intermediate/UnrealSharp/UHT/<TargetType>/<ModuleName>/*.generated.cs`
- 生成器本体：`Plugins/UnrealSharp/Source/UnrealSharpManagedGlue/`

如果当前工作区 vendored 了插件源码，优先看这些：

- `Plugins/UnrealSharp/Source/UnrealSharpManagedGlue/Exporters/FunctionExporter.cs`
- `Plugins/UnrealSharp/Source/UnrealSharpManagedGlue/Utilities/PropertyGetterSetterUtilities.cs`
- `Plugins/UnrealSharp/Source/UnrealSharpManagedGlue/GlueGenerator.cs`
- `Plugins/UnrealSharp/Build/Scripts/BuildCommands/BuildEmitLoadOrder.cs`

## 先跑哪些命令

### 单独编译某个 glue 工程

```powershell
dotnet build "[ProjectPath]\Intermediate\UnrealSharp\UHT\Editor\[ModuleName]\[ModuleName].csproj" -nologo
```

插件模块的 glue：

```powershell
dotnet build "[ProjectPath]\Plugins\[PluginName]\Intermediate\UnrealSharp\UHT\Editor\[ModuleName]\[ModuleName].csproj" -nologo
```

### 重新触发 UHT + UnrealSharp 导出

glue 生成挂在 UHT 里，所以 Editor 目标构建就是重新导出的入口：

```powershell
& "[EngineRoot]\Engine\Build\BatchFiles\Build.bat" [ProjectName]Editor Win64 Development -Project="[ProjectPath]\[ProjectName].uproject" -WaitMutex -NoHotReloadFromIDE
```

> **注意**：Editor 目标构建会重导 glue，但**只重导"自己脏了"的那些模块**——给**别的模块**会实现的接口加方法时，实现模块不会被动重导，表现为 `CS0535`。见「案例 4」。

### 复现启动阶段托管构建

> 占位符：`[EngineRoot]` 指引擎安装根目录（其下有 `Engine\` 子目录）。

```powershell
& "[EngineRoot]\Engine\Build\BatchFiles\RunUAT.bat" BuildEmitLoadOrder -ScriptDir="[ProjectPath]\Plugins\UnrealSharp\Build\Scripts" -Project="[ProjectPath]\[ProjectName].uproject" -OutputPath="[ProjectPath]\Binaries\Managed\net10.0" -TargetConfiguration=Development clp=ErrorsOnly
```

> 旧版的 `dotnet "...\UnrealSharpBuildTool.dll" --Action ...` 写法已失效——该 DLL 不再存在。现在由 UAT 通过 `-ScriptDir` 找到 `UnrealSharp.Automation`。

## 常见案例

### 案例 0：本机能进编辑器，但团队 fresh clone 打开就失败

**注意本代结构与旧版不同**：glue 落在 `Intermediate/` 下，而 `Intermediate/` 通常被 `.gitignore` 排除。所以“仓库里已提交的 glue 不完整”这个旧版经典原因**在当前结构下基本不成立**。

先区分这几类原因：

- 队友没有 .NET 10 SDK，或 SDK 装在非 `Program Files` 路径（见案例 3）
- 队友只打开了 `.uproject` 没编译过 C++，所以 UHT 没跑、glue 从未生成
- `.gitignore` 误伤了 `Script/`（业务源码被排除，导致没有 C# 工程可构建）
- 真的声明或生成器规则有问题，重新导出后仍然报同样的错误

推荐检查：

1. 先按项目实际引擎版本跑一次 Editor 目标构建，优先以 `.uproject` 的 `EngineAssociation` 为准。
2. 单独编译出错的 glue 工程，确认具体缺的是哪个类型。
3. 检查缺失类型对应的原始反射声明是否存在，以及同模块的 UHT 目录里是否真的没有对应的 `*.generated.cs`。
4. 确认 `.gitignore` 放行的是 `Script/**`（业务源码），排除的是 `Intermediate/**` 与 `Script/**/bin|obj`。
5. 确认队友机器上 `dotnet --list-sdks` 能列出 10.x。

不要做的事：

- 不要先手改缺失的 `*.generated.cs`
- 不要先假定是成员机器环境问题
- **不要把 `Intermediate/UnrealSharp/**` 放开到 Git**——引擎侧 glue 有数万个文件

### 案例 1：BlueprintNativeEvent + DeterminesOutputType

问题组合：

- `BlueprintNativeEvent`
- 返回值依赖 `DeterminesOutputType`

这类问题要先区分两层：

- 设计层面：这通常是项目 API 设计本身的高风险组合，因为 override 契约和节点的动态类型推导被混在了一起。
- 生成器层面：如果 UnrealSharp 对这种组合处理不够稳健，生成器也可能需要做降级或保护性导出。

常见表现：

- 某些桥接辅助方法里出现未正确绑定的泛型类型
- 最终导致 `*.generated.cs` 编译错误

设计建议：

- 优先把 `DeterminesOutputType` 放到对外 wrapper 上
- 保持 `BlueprintNativeEvent` 的返回类型和 override 契约稳定

如果当前工作区 vendored 了插件源码，可优先看：

- `Plugins/UnrealSharp/Source/UnrealSharpManagedGlue/Exporters/FunctionExporter.cs`

### 案例 2：SetX(NonConstRefParam) 被当成属性 setter

问题组合：

- 单参数函数
- 名字匹配 `SetX(...)`
- 参数是非 `const` 引用或带 `OutParm` 语义

这类问题更偏生成器规则缺陷，而不是纯设计问题。

常见表现：

- 函数被误生成为 C# 属性 setter
- 生成代码在 `set` 访问器内部处理 out/ref 返回，最终触发类似 `CS0127` 的错误

设计建议：

- 非 `const` 引用参数不要使用典型属性 setter 命名
- 更清晰的动词命名通常更稳

如果当前工作区 vendored 了插件源码，可优先看：

- `Plugins/UnrealSharp/Source/UnrealSharpManagedGlue/Utilities/PropertyGetterSetterUtilities.cs`

### 案例 3：编辑器弹出“找不到 .NET SDK”，但机器上明明装了

现象：编辑器启动时弹出对话框，原文是：

```
UnrealSharp can't be initialized. An installation of .NET 10.0.0 SDK can't be found on your system.
```

检测逻辑在 `Plugins/UnrealSharp/Source/UnrealSharpUtilities/Private/CSDotnetUtilties.cpp` 的 `GetDotNetDirectory()`：

- 读取 `PATH` 环境变量，按分隔符切分
- Windows 下用**字面子串**匹配 `Program Files\dotnet\`（**带结尾反斜杠**）
- 命中后还要确认该目录真实存在
- 版本比较用 `IsVersionGreaterOrEqual(HighestVersion, "10.0.0")`，作用对象是 `<DotNetRoot>/host/fxr/*` 目录名

因此有三种典型的“装了但检测不到”：

1. **SDK 装在用户级路径**（例如 `%LOCALAPPDATA%\Microsoft\dotnet`）——Windows 分支只认 `Program Files` 下的安装。
2. **`PATH` 被改写/规范化过**，结尾反斜杠被剥掉（`C:\Program Files\dotnet\` → `C:\Program Files\dotnet`），`Contains` 匹配失败。在 Git Bash / MSYS 这类会转换 `PATH` 的环境里从命令行启动编辑器时很容易踩到。
3. **只有运行时没有 SDK**——注意 `IsDotNetSdkInstalled()` 实际上只判断“dotnet 目录有没有找到”，并不真的校验 SDK 存在。所以工具栏可能出现，但托管构建会失败。

排查手法：

- 用系统原生环境启动编辑器（不要从会改写 `PATH` 的 shell 里直接起），例如在 PowerShell 里重建 `PATH` 后再 `Start-Process`：
  ```powershell
  $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')
  Start-Process -FilePath '[EngineRoot]\Engine\Binaries\Win64\UnrealEditor.exe' -ArgumentList '[ProjectPath]\[ProjectName].uproject','-log'
  ```
- `dotnet --list-sdks` 应列出 10.x。
- 插件内置了一个测试 CVar `UnrealSharp.SimulateNoDotNetSDK`，可以强制走“未找到”分支来验证这条链路。

另一个对话框是 bindings 库缺失：

```
The bindings library could not be found at the following location:
<path>

Most likely, the bindings library failed to build due to invalid generated glue.
```

这个才是真正的“glue 编译失败”信号，指向案例 1/2 的排查路径。

### 案例 4：改了 C++ 接口后，**别的模块**里的实现类报 `CS0535`

**症状**：给一个 C++ `UINTERFACE` 加了 `BlueprintNativeEvent` 方法，重新构建时报：

```
<ImplementingClass>.generated.cs(34,82): error CS0535:
  "<ImplClass>"不实现接口成员"<IInterface>.<NewMethod>(...)"
```

报错文件在 `Intermediate/UnrealSharp/UHT/**` 下（生成物），而且**接口本身已经刷新**——`<IInterface>.generated.cs` 里新方法**在**，只有**实现类的镜像不在**。第一反应容易怀疑生成器有 bug，其实不是。

**根因**：UnrealSharp 的 glue 导出**按"声明该类型的模块"判脏**，没有沿"实现了哪个接口"建立反向依赖边。所以当**接口的声明模块**与**实现类的所在模块**不是同一个时：

- 接口模块脏了 ⇒ 接口胶水重写（新方法有了）
- 实现类所在模块没脏 ⇒ 它的镜像 `*.generated.cs` **保持旧内容**（缺新方法）
- ⇒ C# 侧那个镜像类声明了 `: IInterface`，却少实现成员 ⇒ `CS0535`

**判别（一眼分辨"陈旧"还是"生成器有 bug"）**：比对两个文件的 mtime，再数一下成员：

```powershell
Get-Item "[ProjectPath]\Intermediate\UnrealSharp\UHT\Editor\[InterfaceModule]\[IInterface].generated.cs" | Select-Object LastWriteTime
Get-Item "[ProjectPath]\Intermediate\UnrealSharp\UHT\Editor\[ImplModule]\[ImplClass].generated.cs"   | Select-Object LastWriteTime
```

接口胶水是**本次构建**的时间、实现类镜像是**旧日期** ⇒ 陈旧，不是 bug。再 grep 镜像里缺哪个成员即可确认。

**处置**：**不要手改生成物**，只要让**实现类所在模块重新导出**。任选其一：

- **最小**：把该模块的**任一源文件 mtime 触碰一下**——内容零改动，`git status` 保持干净：

```powershell
(Get-Item "[ProjectPath]\Source\[ImplModule]\Public\...\X.h").LastWriteTime = Get-Date
```

- 或清理重建该模块 / 全项目的 `Intermediate`。

**边界（别把结论放大）**：

- **纯 C++ 宿主不受影响**——没有 glue 镜像这回事。
- **只在增量构建下发生**；`Intermediate` 被清过、或 fresh clone 的机器**本来就不会踩到**（全量重导）。
- 所以这是**构建层的增量假设失效**，不是 C++ 反射契约的问题：宿主**源码**确实零改动——对外表述宜写成「宿主源码零适配；UnrealSharp 宿主需重导实现模块的 glue」，别写成"什么都不用做"。

**预防**：给**别的模块**会实现的接口加方法时，顺手把实现模块也 dirty 一下，不要指望 UHT 会替你把这条依赖拉过来。

### 案例 5：按类名找托管类失败——**UClass 名带 BP 生成后缀 `_C`**

**症状**：C++ 侧（或编辑器工具、控制台命令）按名字查找某个 C# 类型，报"**未找到类 `XxxYyy`**"，而日志显示该类**早已注册成功**：

```
LogBlueprint: Compiling Blueprint '/Script/<Assembly>.XxxYyy'
```

**根因**：UnrealSharp 的托管类型是**蓝图生成类**（`UCSClass` 的 `ClassGeneratedBy` 非空）。`UCSManagedTypeCompiler::CreateField` 用
`FCSMetaDataUtils::GetAdjustedFieldName` 生成名字（`Source/UnrealSharpCore/Private/Utilities/CSMetaDataUtils.cpp`）：

- **命名空间支持关闭**：`EngineName`（= C# 类名去 `U` 前缀；`UTcsDevGcProbeDriver` → `TcsDevGcProbeDriver`）
- **命名空间支持开启**：`<Namespace>_<EngineName>`（点替换成下划线）

而**这个名字给的是 Blueprint**（`CreateOrUpdateOwningBlueprint` 里 `NewObject<UCSBlueprint>(Package, *BlueprintName, …)`）；
UE 为它生成的**类**才是那个 `UClass`，且带 **`_C`** 后缀 ⇒ 按 `EngineName` 精确匹配 `GetName()` **恒不命中**。
（同名不可能共存于一个 package ⇒ 这是"两者中必有一个带后缀"的直接推论。）

**修法（按推荐顺序）**：

1. **用结构性判据，别按名找**：遍历 `TObjectIterator<UClass>` 时判 `Candidate->IsChildOf(基类::StaticClass())`（接口同理）——**唯一不依赖命名**的路径。
2. 名字只作**优先级**、不作门槛：精确 `EngineName` > 精确 `U` 前缀名 > **名字"包含"**（兜住 `_C` 与命名空间前缀）> 基类命中。
3. **失败必须自曝**：把库里名字像的候选**连同父类与抽象位**打进日志——一次失败即可区分"程序集没加载"与"托管基类没解析"。
4. **别用 `NewObject<T>(Outer, Class)` 试错**：类不是 `T` 派生时它走 `CastChecked` = **断言（可能崩）**；改 `NewObject<UObject>` + 安全 `Cast`，把崩溃换成可读错误。

**对照事实（判断"是哪一支"）**：托管类的父类由 C# 侧基类决定（`CSManagedClassCompiler` 里 `Field->SetSuperStruct(NewSuperClass)`），
故 `IsChildOf` 通常可用；若它也不成立，说明托管基类没解析——C# 基类所在 **glue 程序集**必须先于用户程序集加载（见 `LoadOrder.json` 的 `Priority`：glue 100 / user 0）。

**实测记录（2026-10-03）**：某观测装置首跑即因此失败（`未找到驱动类`）；加了三路并集 + 自曝候选后，下一轮日志直接打出
`驱动类解析为 TcsDevGcProbeDriver_C（候选 2 个）`——一次失败定位根因，未再猜第二轮。

### 案例 6：**新增 C++ 模块后 glue 不产出，且全程零报错**——stamp 判断恒真，glue 解决方案永不重生成

**症状**（2026-10-14 实测，排查代价最高的一例——**所有环节都不报错**）：

- 给工程**新增了一个 C++ 模块**（模块里带 `UCLASS`），编译通过；
- UHT 阶段**确实跑过** glue 构建（`Binaries/Managed/net10.0/GlueCode.LoadOrder.json` 时间戳会更新）；
- 但 `Binaries/Managed/net10.0/` 下**始终缺该模块的 `*.dll`**；
- 于是引用该模块基类的用户 C# 工程编译报 `CS0234` / `CS0246`（找不到命名空间/类型）；
- **没有任何一条日志说"缺了哪个项目"**。

**根因**：`Build/Scripts/BuildCommands/BuildUserGlue.cs` 的 `IsSolutionStampSame`：

```csharp
return glueProjectPaths.ToList().SequenceEqual(glueProjectPaths);   // ← 拿自己和自己比
```

**它把 `glueProjectPaths` 与自身比较**（应为"与 stamp 里记录的上次项目列表"比）⇒ **恒为 true** ⇒
只要 `UnrealSharpSolutionStamp.json` 存在，`GenerateSolution` 就被跳过 ⇒
`Intermediate/UnrealSharp/Build/<Target>/UnrealSharpGlue.sln` **永不重新生成** ⇒
新模块的 glue csproj 虽已生成（在 `Intermediate/UnrealSharp/UHT/<Target>/<Module>/`），
但**不在解决方案里**，构建自然不产出它的 dll。既有模块不受影响，所以症状只在"新增模块"时出现。

**判据（定位它）**：比对两个时间戳，这是最快的判别法——

| 文件 | 若出现此情况 |
|---|---|
| `Intermediate/UnrealSharp/Build/<Target>/UnrealSharpSolutionStamp.json` | **较新**（本轮 glue 构建跑过） |
| `Intermediate/UnrealSharp/Build/<Target>/UnrealSharpGlue.sln` | **较旧**，且 grep 它**不含新模块的 csproj** |

两者时间戳不一致 + sln 缺项 ⇒ 即本案例。

**修法**：删掉那份陈旧 sln 与 stamp，强制重生成：

```powershell
Remove-Item "<Project>\Intermediate\UnrealSharp\Build\<Target>\UnrealSharpGlue.sln",
            "<Project>\Intermediate\UnrealSharp\Build\<Target>\UnrealSharpSolutionStamp.json" -Force
# 然后任意触发一次 UHT（改一个反射声明所在的头文件，或跑一次 Editor 目标构建）
```

**实测记录（2026-10-14）**：删掉两份文件重编后，`UnrealSharpGlue.sln` 时间戳刷新且新含该模块项目，
对应 `*.dll` 立即产出（`Emitting assembly load order 'GlueCode' for assemblies: …`）。
**注意**：`Intermediate/` 是生成物目录（本 Skill 的工作规则禁止手改其内容）——
**删除陈旧生成物以触发重建**不属"修改生成物"，是标准处置；但**不要**手工编辑 sln 内容。

### 案例 7：**无头 / 独立 PIE 下编辑器不构建用户 C# 代码**——`BuildUserSolution` 被主动跳过

**症状**（2026-10-14 实测）：用 `-unattended`（或 `-game`）无头启动编辑器，期望它像交互式启动那样
自动构建用户 C# 代码，结果 **`Binaries/Managed/` 下始终没有用户程序集**，且**不报错**。
日志里还可能看到 `LogUnrealSharp: Error: Property generator is not initialized`（与本条无关的另一现象）。

**根因**：`Source/UnrealSharpUtilities/Private/CSDotnetUtilties.cpp` 的 `BuildUserSolution()`：

```cpp
bool UnrealSharp::DotNetUtilities::BuildUserSolution()
{
    TArray<FString> ProjectPaths;
    Project::GetAllProjectPaths(ProjectPaths);
    if (ProjectPaths.IsEmpty()) { return true; }

    // ★ 这两条直接 return true —— 即"当作构建成功"，实际什么都没做
    if (FCSUnrealSharpUtils::IsStandalonePIE() || FApp::IsUnattended())
    {
        return true;
    }

    return Build::BuildUserSolution(Dialogs::MakeOkCancelDialogOnError());
}
```

其中 `IsStandalonePIE()` = `!GIsEditor`（`WITH_EDITOR` 下）。**两个条件是独立的**，
所以"`-game` 无头"和"`-unattended` 编辑器"**都**落在跳过分支里 ⇒
**不要指望无头启动编辑器会构建用户代码**（这是设计行为，不是故障）。

**修法（无头/CI 场景的正确姿势）**：手动跑 UAT 的 `BuildUserSolution`，
**且 MUST 带 `-ScriptsForProject=<uproject>`**：

```powershell
& "<Engine>\Engine\Build\BatchFiles\RunUAT.bat" BuildUserSolution `
  -project="<Project>.uproject" `
  -ScriptsForProject="<Project>.uproject" `
  -TargetConfiguration=Development `
  -OutputPath="<Project>\Binaries\Managed\net10.0"
```

- **`-ScriptsForProject` 不能省**：不带它时 UAT 不会加载 UnrealSharp 的脚本模块，
  报 `Failed to find command BuildUserSolution`（这条报错**具有误导性**——命令是存在的，是脚本没加载）。
- 成功时会打印：
  `Emitting assembly load order 'UserCode' for assemblies: <...>`，
  且产物落在 `-OutputPath` 指向的 `Binaries/Managed/<tfm>/`。
- 与 `references/02-build-generation-and-hot-reload.md`「推荐命令」节里**启动阶段**的
  `-ScriptDir` 写法互补：`-ScriptDir` 是"显式指定脚本目录"，`-ScriptsForProject` 是"按工程加载"，
  两条都能让 UAT 发现 `UnrealSharp.Automation`；无头手工构建时用后者更省事。

**判据（判断我该走哪条）**：启动流程**是**交互式编辑器 ⇒ 自动构建会发生，不必手动跑；
**无头 / CI / 我只要构建产物** ⇒ MUST 手动跑上面这条命令。

### 案例 8：**`StaticLoadClass<T>` 加载「C# 类的蓝图子类」必然失败**——它拿骨架类做基类校验

**症状**（2026-10-16 实测）：C# 定义了 Actor 类（`ATbnsDevUnitActor`），为其建了蓝图子类（配 Mesh），
用 `StaticLoadClass<ATbnsDevUnitActor>(蓝图类路径)` 加载 ⇒ 抛 `InvalidOperationException`，
而引擎在日志里已给出更具体的一句 **Warning**：

```
BlueprintGeneratedClass /Game/X/BP_Unit.BP_Unit_C is not a child class of
CSSkeletonClass /Script/<Assembly>.SKEL_TbnsDevUnitActor_C
```

**极易误判**：看到「is not a child class」会第一反应去查**蓝图自己的 ParentClass**——
但本例用户确认蓝图 ParentClass 正确无误 ⇒ **真因在加载 API 一侧，不在资产**。

**根因（引擎源码级）**：

1. UnrealSharp 的 `StaticLoadClass<T>`（`UnrealSharp/Extensions/CoreUObject/Object.cs`）内部先取
   `basePtr = NativeReflectionHelper.GetNativeField<T>()`——对 **C# 定义的类型**，这拿到的是
   **`SKEL_` 骨架类**（C# 类的反射占位）；
2. 它把该指针作为**期望基类**传给引擎 `StaticLoadClass`；
3. 引擎 `UObjectGlobals.cpp` 的校验是：
   ```cpp
   UClass* Class = LoadObject<UClass>(InOuter, InName, ...);
   if (Class && !Class->IsChildOf(BaseClass)) { Class = NULL; }   // ← 判否即返回 null
   ```
4. 而**蓝图子类的父类链是「真实类」，不经过 `SKEL_` 骨架类** ⇒ `IsChildOf` 判否 ⇒ 返回 null。

⇒ **`StaticLoadClass<T>` 只适合加载 C# 类本身，不适合加载它的蓝图子类。**

**修法：改由 C++ 侧加载，再把「类引用」注入 C#**（即「C++ 加载、C# 使用」）：

```cpp
// C++ 侧：用 AActor 做期望基类——蓝图类是它子类，必然通过校验
UClass* UnitClass = StaticLoadClass(AActor::StaticClass(), nullptr, *ClassPath);
// 判有效后写入驱动对象的 UPROPERTY（TSubclassOf<AActor>）传给 C#
OutDriver->UnitActorClass = UnitClass;
```

```csharp
// C# 侧：不再自己加载，直接用注入的类（TSubclassOf 是结构体，用 IsValid 判有效）
if (!UnitActorClass.IsValid) return default;
return UnitActorClass.As<ATbnsDevUnitActor>();
```

**两条附带纪律**（同一场景实测踩到）：

1. **类路径 MUST 为 `<包路径>.<类名>`**：`/Game/X/BP_Unit` 是**资产路径不是类路径**；
   蓝图类名 = 资产名 + `_C` ⇒ `/Game/X/BP_Unit.BP_Unit_C`。
2. **回退 MUST 同时恢复「推进来源」**：若加载失败时只把「用真实 Actor」的标志关掉、
   却忘了恢复「纯逻辑模式」，代理会**没有任何东西推进它** ⇒ 看门狗超时 ⇒ `MS_Stuck`、
   场景从全绿掉到失败（实测 8/8 → **4/8**，且症状看起来像被测插件缺陷）。
   判据：**回退要按「实际可用性」判定，而不是按「用户有没有传参数」**。

**判据一句话**：**日志里 `SKEL_` 出现在基类校验报错里 ⇒ 加载 API 选错了，别去改蓝图。**

**相关写法**：C# 类实现该接口时的方法形态（`BlueprintNativeEvent` 的「两半」写法）见
[03-csharp-authoring-patterns.md](./03-csharp-authoring-patterns.md) 的 `UInterface` 节。

### 案例 9：**改了反射声明（增删 UPROPERTY）后 C++ 编译通过，但运行时 `0xC0000005` 崩在 glue 静态构造**

现象：C++ 侧删掉/改名若干 `UPROPERTY` 后，UBT 编译 `Result: Succeeded`，但一跑就硬崩（退出码 `-1073741819` = `0xC0000005`，PIE 下表现同样是硬崩），
调用栈形如：

```
Fatal error.
0xC0000005
   at UnrealSharp.Interop.Bind_FProperty.CallGetPropertyOffset(IntPtr)
   at UnrealSharp.<插件命名空间>.<被改的类>..cctor()          ← 静态构造
   at ... UObject.NewObject[...]
   at <宿主 C# 代码>
```

**根因**：**glue 产物陈旧**。C++ 侧字段已删，但运行时加载的 glue dll 仍按旧字段表在静态构造里 `CallGetPropertyOffset` ⇒ 属性不存在 ⇒ 访问违例。

**为什么 C++ 编译通过还不够**：glue 是**另一条构建链**（`反射声明 → UHT 导出 → ModuleFactory → glue csproj → Binaries/Managed`）。
UBT 编译 C++ 与重新生成/搬运 glue 是**两个阶段**，前者成功不蕴含后者发生。

**判据（三步核时间戳，缺一不可）**：

```powershell
# ① glue 源码（由 UHT 生成）——应晚于你的头文件改动
#    <插件>/Intermediate/UnrealSharp/UHT/<Target>/<Module>/<Type>.generated.cs
# ② glue 编译产物
#    <插件>/Intermediate/UnrealSharp/UHT/<Target>/<Module>/bin/<Config>/net10.0/<Module>.dll
# ③ 运行时实际加载的（PIE 日志里的 AppAssemblyPath 所指）
#    <项目>/Binaries/Managed/net10.0/<Module>.dll
Get-Item <上述三个路径> | Select-Object FullName,LastWriteTime,Length
```

**⇒ 崩溃签名判据**：③ 明显早于 ①（哪怕 ① ② 都是新的）⇒ 就是本条。

**修法（按优先级）**：

1. **让 UBT 重跑 glue 阶段**：删 `<项目>/Intermediate/UnrealSharp/Build/<Target>/UnrealSharpSolutionStamp.json` 再触发一次 Editor 目标构建。
   该 stamp 只比对**工程路径列表**（`BuildUserGlue.cs:89-107`），路径没变就会跳过解法生成；
   但 glue 工程本身的增量判定在 `ModuleFactory.SyncModuleProjects`（`ModuleFactory.cs:60` 的 `if (!anyProjectChanges && !anyGlueDirty) return;`）。
2. **直接编译 glue 工程**（`dotnet build <glue>.csproj -c Development`）——**注意它只写到 `bin/<Config>/net10.0/`，不会进 `Binaries/Managed/`**。
3. **兜底：手工同步产物**。当 ② 已是新的而 ③ 陈旧时，把 ② 拷到 ③ 是**结果正确**的修法，且可用时间戳验证。

**一条实测的误判教训**：本会话中我删了 stamp 但用了不存在的命令入口（`RunUAT BuildUserGlue` → `Failed to find command BuildUserGlue`），
白费一轮。**`BuildUserGlue` 是 UnrealSharp.Automation 的命令，经 `ModuleFactory` 在 UBT 构建插件时内部调用，不是 UAT 顶层命令**——别想手动点名调它。

**预防**：改任何**反射声明**（`UPROPERTY` / `UFUNCTION` / `UCLASS` 增删改名）后，
除了 C++ 编译，**MUST 额外核对 ③ 的时间戳**，或干脆重新触发一次完整 Editor 构建。

## 哪些日志是非阻塞的

下面这些信息不一定等于失败：

- `Could not find assembly for project ... Skipping.`
- 一些 `CS0169`、`CS0414` 级别的 glue warning
- 某些 editor-only 或 developer-only glue 缺失但 Action 最终返回 0
- `LogGameProjectGeneration: ... requires update` —— `.uproject` 未声明 `SupportedTargetPlatforms` 时的信息级提示

真正决定成败的是：

- `UnrealSharp.Automation` 构建命令的退出码
- 具体 glue 工程是否报 error
- `BuildEmitLoadOrder` 是否最终完成

另外要注意：托管运行时初始化失败走的是 `UE_LOGFMT(LogUnrealSharp, Fatal, ...)`（见 `Plugins/UnrealSharp/Source/UnrealSharpCore/Private/DotNet/CSDotNetRuntimeHost.cpp`），Fatal 会直接中止启动——这类日志不是警告，不要当噪声忽略。

## 如果插件源码刚更新过

官方 Quickstart 提醒：

- 如果你是通过比较容易产生过期二进制的路径编译的插件，更新 Git 后可能需要清理项目或插件的 `Binaries/`、`Intermediate/`。

在本代结构下还要额外注意两点：

- **glue 生成挂在 UHT 上**，所以改了 C++ 反射声明后必须重新跑一次 Editor 目标构建，光改 C# 是刷不出新 glue 的。
- 插件自身有两个程序集产物要一起刷新：`Build/Scripts/bin/Development/UnrealSharp.Automation.dll` 与 `Source/UnrealSharpManagedGlue/bin/**/UnrealSharpManagedGlue.dll`。它们由 UBT 在构建期自动重建，不要手工拷贝。
