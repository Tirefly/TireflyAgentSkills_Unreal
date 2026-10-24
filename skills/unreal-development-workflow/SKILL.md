---
name: unreal-development-workflow
description: Unreal 项目开发的执行哲学、验证纪律与框架边界判据（Tirefly 用户规范）。任何 Unreal 玩法/系统/插件/编辑器工具/UnrealSharp 开发任务开始时使用：默认禁止 TDD，直接实现加编译/构建验证，编辑器自动化不可用时标注人工验证点，不因流程需求发明自动化测试。**★ 硬禁令：除 AutomationTest 与 CommandletTest 外，任何测试 MUST NOT 用无头执行（`UnrealEditor-Cmd -game/-unattended/-nullrhi/-ExecCmds` 一律禁止），要测就 PIE 测**（headless 测试 / 无头跑测 / 命令行跑验收 / 无头取读数 / headless test / PIE acceptance）。设计或审查可复用插件/框架的 API、Def 字段、内置策略、默认值、宿主扩展点时亦 MUST 使用——承载四条边界判据（形状层/内容层分层、字段粒度检查点、取值归属优先于有无消费者、第三态「契约默认」双条件）与主判据"凡是需要宿主词汇的内置策略，框架一律不提供"，以及插件边界审计的产出要求（不许删名单）。framework boundary, plugin vs host, reusable plugin design, built-in strategy, default value, contract default, 框架零默认, 内置策略边界。
---

# Unreal 开发工作流（Tirefly 规范）

## 验证哲学（默认纪律）

- Unreal 项目开发默认禁止 TDD：不使用 `test-driven-development` 技能、红绿重构循环、测试先行实现或 TDD 式规划；仅当用户明确请求该特定任务的测试时才添加。
- 不要仅为满足通用 agent 工作流或 Superpowers 技能而添加自动化测试。
- 规划 Unreal 工作、OpenSpec 任务或验证流程时，默认不设计自动化测试任务/流程步骤；用户明确提到自动化测试时才添加。
- 复杂实时玩法：优先直接实现 + 编译/构建验证。
- 编辑器自动化不可用时：明确标注人工验证点，不强行测试先行循环。
- 自动化测试仅在用户明确要求、或既有项目已要求对进行中变更做特定测试更新时添加。

### ★ 无头执行绝对禁止——只有 PIE 能测（硬门禁，2026-10-24 用户立，推翻 2026-10-15 旧条款）

> **条款（禁止式，不是提醒）**：**除了 `AutomationTest` 与 `CommandletTest` 这两类之外，
> 任何测试都 MUST NOT 用无头方式执行。要测，就 PIE 测。**
>
> - **MUST NOT** 用 `UnrealEditor-Cmd.exe -game` / `-unattended` / `-nullrhi` / `-ExecCmds` 之类跑任何验收、
>   探针、控制台命令、资产生成、预览打印；
> - **MUST NOT** 为了"先拿个快读数"而跑无头——**没有"先跑无头再跑 PIE"这种顺序**（见下"本条款推翻什么"）；
> - 唯一的两个例外是 **`AutomationTest` 框架**与 **`CommandletTest`**（`UCommandlet` 派生），
>   它们本就为无头设计，**不在此禁令范围内**；
> - 无法跑 PIE（编辑器起不来 / MCP 断开 / 无 PIE 世界）时：**MUST 如实登记「PIE 未取」并写原因**，
>   该任务 **MUST NOT** 标记完成——**留痕不等于豁免，也不构成"那我改跑无头"的理由**。

#### 本条款推翻什么（MUST 知道被推翻的旧文，否则会照着旧文再犯）

| 2026-10-15 旧条款 | 2026-10-24 现行 |
|---|---|
| 标题「无头绿不构成验收」——**隐含允许**跑无头，只是"不算验收" | **禁止跑**：无头连"过程读数"都不允许产出 |
| 「**顺序**：先跑无头（快、可脚本化、便于多轮复现），**再跑 PIE**」 | **该顺序已被删除**。无头不是"跑过但不算数"，是"不许跑" |
| 「两者**都要**，不是二选一」 | **只要 PIE**。无头读数的价值被判定为小于它带来的误判风险 |
| 「PIE 命令面：无头跑不了的那些命令 **MUST** 在 PIE 里补跑」 | 反转了：**全部**命令都在 PIE 里跑，不存在"无头跑得了的那部分" |

**为什么旧条款不够**（实测教训，2026-10-24 本会话）：

旧条款说"无头绿不算验收"，于是**"跑无头取个过程读数"看起来依然合规**——我就是在同一天、
明知这条纪律存在的前提下，用 `UnrealEditor-Cmd -unattended -nullrhi -ExecCmds=Tgfs.Config.Preview`
跑了配置 DA 的预览与落盘，并把它的读数当成结论写进了设计文档。

⇒ **"绿不算验收"留了一道口子，而模型会从这个口子里钻过去。** 判据必须是**禁止执行**，不是**降低效力**。

#### 为什么必须禁止（不只是纪律偏好）

两条路线的覆盖面差异是**双向**的，无头那侧通常是假绿灯：

| 方向 | 形态 | 实测依据 |
|---|---|---|
| **只在 PIE 可见** | **命令在无头下根本不存在** | 2026-10-15 TCS `PLN-REFACTOR-1` Task 6：`Tcs.Test.State.Run` 是 `FAutoConsoleCommandWithWorldAndArgs`，无头没有 PIE 世界 ⇒ 整条命令不跑。它刚好抓住一处发现层回归（基线 **26/0** → 实测 **6/9**）⇒ **无头绿即收工 = 完整漏过** |
| **只在编辑器可见** | **缺陷表现为"编辑器起不来"** | 同轮：Entity 词汇归一漏扫 LAC 的 C# 夹具（`Script/` 3 处旧方法名）⇒ 症状是编辑器启动时 UnrealSharp 构建失败。无头**不触发** UnrealSharp 构建 ⇒ **无头全绿，编辑器打不开** |
| **内容装配状态** | **无头下资产发现常为 0 条** | `AssetRegistry` 不做编辑器级扫描 ⇒ 凡"内容已装载 / 表非空 / 恰好只有一个"这类**前提取自环境**的判据，无头侧必然不同且通常假绿（详见记忆卡 `MEM-20261010-01` 的五个机制面） |

#### 那我的装置到底该怎么跑

| 你要验证的 | 走哪条 |
|---|---|
| 玩法 / 系统 / 流程 / 资产逻辑，控制台命令 | **PIE**，见 [references/pie-acceptance.md](references/pie-acceptance.md) |
| 需要断言、且能用引擎测试框架表达 | `AutomationTest`（例外 ①） |
| 需要整进程跑一个 `UCommandlet` | `CommandletTest`（例外 ②） |
| 编译 / 构建验证 | **不算测试**，UBT 编译照常（`unreal-cpp-compile`）；但仍 MUST NOT 顺手在编完后跑无头逻辑 |
| 纯静态检查（grep / 自证脚本 / 文档校验） | 照常，不涉及 UE 进程 |

> **怎么跑见 [references/pie-acceptance.md](references/pie-acceptance.md)**（MCP 驱动链路 + 五条实测约束 + 脚本骨架）；本节只管"为什么禁止无头、只能 PIE"。

## 参考文档（references/）

| 文档 | 内容 |
|---|---|
| [pie-acceptance.md](references/pie-acceptance.md) | **经 MCP 驱动编辑器跑 PIE 验收**：链路、五条实测约束（会话有状态 / FillForm 前先 Click / 不按 Escape / 每轮独占 PIE / 用 pwsh 7）、标准脚本骨架、累积日志的切分、复现性判据、排查表 |

| 你要做的事 | 先读 |
|---|---|
| 要在编辑器里跑验收命令（PIE 路线） | [pie-acceptance.md](references/pie-acceptance.md) |
| 判断"这条能不能用无头跑" | 本文「**无头执行绝对禁止**」节（答：除 AutomationTest / CommandletTest 外一律不能） |
| 经 MCP 改资产 / 读属性 | [pie-acceptance.md](references/pie-acceptance.md) §1（入参口径）+ §8（执行边界） |
| 设计验收判据时，判断"这条 MCP 读不读得到" | [pie-acceptance.md](references/pie-acceptance.md) §8「取证面分流」 |

## 与其他 Unreal 技能的分工

- C++ 编译（引擎检测/UBT 路径/项目刷新/编译/失败排查）：`unreal-cpp-compile`。
- C++ 风格（创建/修改/审查/格式化前）：`unreal-cpp-style`。
- GameplayTag（域划分/层级/命名/声明位置/改名重定向/引擎机制事实）：`unreal-gameplay-tags`。
- UnrealSharp（C# 预检流程/诊断链路）：`unrealsharp-agent-skill`。

## 框架与宿主的边界（可复用插件/框架的设计判据）

> **适用**：设计或审查**可复用插件/框架**（要交付给多个宿主项目的那种），判定"某个字段/策略/默认值该不该由框架内置"。
> **主判据（用户 2026-09-30 锐化）**：**凡是需要宿主词汇的内置策略，框架一律不提供。** 检查点 = **该策略/字段引用了什么词汇**——只引用框架自身契约（如"实体有位置"、"属性值是个数"）⇒ 可内置；引用宿主属性名 / Tag 词表 / 阵营关系 / 元素表 / 职业概念 ⇒ 归宿主。
> **先例**：`Documents/combat-system-design/research/boundary-audit.md`（TCS 插件全量审计：违规清单 + 32 项"不许删名单"）。**该文件里的 32 项是删除禁令，清理前 MUST 先读。**

四条判据（缺任一条都会导致误判）：

1. **分层判据：形状层 / 内容层**——**形状层**（结构 / 协议 / 时序 / 身份机制）属框架；**内容层**（具体阶段构成 / 元素表 / 公式 / 职业概念）归宿主。
   **豁免的精确边界（MUST，否则这条会变成万能挡箭牌）**：判据 2 授权的是"**提供一个可被宿主整体替换的默认模板**"这一**形状层产物**，即"框架自带默认内容 ≠ 框架决定内容"。但豁免**只覆盖"默认模板组装了哪些步骤"，不覆盖"已被组装进默认模板的步骤，其执行器内部的硬编码"**——后者的阈值与模型**无豁免**。
   同理：**"可选件库里存在某个词" ≠ "框架替宿主决定了阶段构成"**。判"哪些步骤存在"是内容层，但把可选件**留在库里而不组装**恰恰是"不下结论"的证据。
2. **字段粒度检查点**：拿到一个自带默认值的字段，问一句——**"该字段取值是否必然是宿主本体论，或框架自下的玩法结论？"**
   - 取值**必然**是宿主本体论（如"扣哪个属性" ⇒ `Health` 是项目词） ⇒ 框架 **MUST NOT 填值**，只提供空槽位 + 请求方指定的机制；
   - 取值是**框架自下的玩法结论** ⇒ 越界；
   - 取值只引用框架自身契约、且可被宿主覆盖 ⇒ 第三态，合规。
3. **判据优先级：取值归属 > 有无消费者**。决定一个字段归谁，看**它的取值从哪来 / 谁决定它的值**，**不是**看"现在有没有人读它"。
   - **"零消费者"不是判违规的充分理由**（台账里的"R3 无消费者"这类版本注记 MUST NOT 被读成删除依据）；
   - **"有消费者"也不能证明它归框架**；
   - 反过来说：若一个值被框架**钉死**（即便有消费者），它仍然违规——因为问题在取值归属，不在消费者。
4. **第三态「契约默认」（双条件，MUST 同时满足）**：框架**提供默认值** ⇒ ① **只引用框架自身契约**；② **运行期可被宿主覆盖**。
   判据一句话："**该默认值能不能被宿主换掉？覆盖点在哪一行 API？**"——答不出来就不是契约默认。
   | 缺失的腿 | 得到的东西 | 处置 |
   |---|---|---|
   | 缺 ① | **策略越界**（框架引用了宿主词汇） | 移出框架或改由宿主注入 |
   | 缺 ② | **框架内定**（不可替换的框架模型） | **不是删掉它**，而是给它一个覆盖点（带中性默认实现的委托方法即可把"框架内定"升格为"契约默认"） |
   | ①② 都满足，但该默认值**压过了宿主已有的配置点** | **契约覆盖**（比缺 ② 更重的一档） | 删掉框架的钳制，把决定权交回宿主配置点 |

**为什么必须命名第三态**：不命名它，后续清理会按"框架零默认"把合法接缝当越界删掉。**这批东西表面全像"框架下了玩法结论"**：框架自带默认选择器（`FTcsSelSelf`）· 空过滤器 = 通过 · "实体有位置"的查询接口 · 委托接口的五个中性默认实现（必中 / 不暴击 / 无元素 / 原样返回 / 无护盾）· 官方默认模板骨架 · 封闭枚举的数学全序（覆盖带四值 / 运算带五带）。删它们的代价不是"少个便利"，而是**框架编不过、或跑不通一次最小流程**。

**判"合规"也要给论证**：不许只写"看起来没问题"。标准写法 = **它引用的词汇是什么（逐个说清）+ 它属于第几态 + 被打掉后覆盖点在哪**。其中最需要论证的是"**看似玩法结论、实为单位元**"的那类默认值——论证靠**对称性**：`1.0`（必中）与 `0.0`（不暴击）在各自的判定式里**都落在"该阶段不改变流程走向"的那一侧**；框架若要下玩法结论，会去挑一个**有区分度**的值。

**审计纪律（与本节的产出配套）**：任何"找违规"的审计，除违规清单外 MUST 同时产出 ① **"合规但极易被误判"的项，每项附论证**；② **判定规则的适用边界**（尤其第三态）；③ **审计者对自己判据的异议**（要求它反驳规则本身，而不是只在规则内打分）。**审计报告若只能用于"删东西"、不能用于"拦住删东西"，就是不合格的。** 另一必查项：审计提出的**新判据要立刻回溯扫一遍它自己的清单**——先给"违规清单"再给"新判据"而不回溯，是这类审计最常见的自相矛盾形态。

## ★ 启动 UnrealEditor 的环境纪律（工具用法，MUST 守）

> **本节是动作规则，不是排障知识。** 同一条事实在 `unrealsharp-agent-skill` 的「案例 3」里有**机理**记载（为什么检测不到），
> 但那份记载是**排障形态**——它回答"为什么"，不回答"我该怎么做"。**Agent 读排障知识不会把它读成禁令**，
> 于是同一个错误在本会话里连犯三次（C# 编译一次、headless 跑测两次）。故在此立**动作规则**。

**规则**：凡启动 `UnrealEditor.exe` / `UnrealEditor-Cmd.exe`（含 headless 跑测、PIE、自动化测试），
**MUST 用 `pwsh`（PowerShell）启动，MUST NOT 用 `ops_bash`（Git Bash）启动。**

**为什么**（源码级，`Plugins/UnrealSharp/Source/UnrealSharpUtilities/Private/CSDotnetUtilties.cpp:57-86`）：
`GetDotNetDirectory()` 从**进程 PATH** 里逐条找同时满足两个条件的条目——
① 字面含 `Program Files\dotnet\`（**含结尾反斜杠**）；② `FPaths::DirectoryExists(该条目)` 为真（**必须是 Windows 路径**）。

| 启动 shell | PATH 中的条目 | ① 结尾反斜杠 | ② Windows 路径 | 结果 |
|---|---|---|---|---|
| `pwsh` | `C:\Program Files\dotnet\` | ✅ | ✅ | 通过 |
| `ops_bash`（Git Bash/MSYS） | `/c/Program Files/dotnet` | ❌ 被剥掉 | ❌ MSYS 风格 | **失败** |

⇒ 用 `ops_bash` 启动 UE 的**症状**：弹框 `UnrealSharp can't be initialized. An installation of .NET 10.0.0 SDK can't be found on your system.`
（**即使 `dotnet --list-sdks` 明明列出 10.0.401**）；headless 下则是静默早退或 `0xC0000005`。

**⚠ 一条实测的误诊陷阱（本会话亲身踩过）**：`ops_bash` 里 `echo $PATH` 显示的长度与内容**看起来完全正常**
（885 字符、含 `/c/Program Files/dotnet`）——所以**"PATH 空不空"这个检查方向是错的**，
真正的判据是**条目形态**（结尾反斜杠 + Windows 路径形态）。别再用"PATH 是否为空"自查。

**正确姿势**：

```powershell
# ✅ 用 pwsh；必要时显式重建 PATH 兜底
$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')
# 启动 GUI 编辑器（PIE 验收的前提），MUST NOT 用 UnrealEditor-Cmd 跑逻辑
& 'E:/UnrealEngine/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe' $UP
```

> **⚠ 本节的 PATH 判据同样适用于 `UnrealEditor-Cmd`**（编译、`AutomationTest`、`CommandletTest` 仍可能用到它），
> 但**逻辑验收 MUST NOT 走 `-Cmd` + `-ExecCmds`**——那是无头，已被「无头执行绝对禁止」条款封禁。
> 两者的区别：**编译/自动化测试/命令⾏工具链用它合法；跑玩法逻辑用它违规。**

**同类判据（可外推）**：凡"**某个外部工具的探测逻辑读 PATH 或环境变量**"的场合，
`ops_bash` 与 `pwsh` 的**环境形态不同**（前者经 MSYS 转换）。**判定依据是探测代码要什么形态，不是"变量有没有值"。**

## 引擎机制事实（编译失败高发点速查）

本节承载引擎行为的地面真相——与文档措辞冲突时以实测为准（2026-09-10 TCS R3 Task 0 编译实证）：

- **API 导出宏按模块名派生，与插件名无关**：宏 = 大写模块名 + `_API`（模块 TcsCore → `TCSCORE_API`；引擎实证：AudioGameplay 模块 → `AUDIOGAMEPLAY_API`）。设计/计划文档写"插件名_API"时，以实际编译模块名为准。
- **导出宏只给"有 out-of-line 成员或反射符号"的类型，全内联值类型不加**（2026-09-16 TCS Task 4 链接实证）：宏会让消费方去别的 DLL **导入**符号，而 MSVC 只为"本模块自己用到的类型"生成导出符号——本模块从未实例化的类型（无 out-of-line 成员、无 UHT 生成物）在消费方以 LNK2019 炸开（实测：`FTcsSourceHandle` 的隐式默认构造、`XxxRegistry::Allocate()` 这类全内联成员）。判据：该类型有没有定义在本模块 `.cpp` 里的成员、或 UHT 生成的 `Z_Construct_*`/`StaticStruct`（反射 USTRUCT / UINTERFACE / UCLASS 有，纯 C++ 账本值类型没有）。**根治方式是去掉宏**（消费方各自在头内实例化，ODR 安全），不是"在本模块补一处强制实例化"。
- **"进程唯一"的计数器 MUST 出线 + 导出；头内联 `static` 成员/内联变量做不到**（2026-10-04 TCS R5 Task 0 Step 3 实证）：把 header-only 发号器（`XxxRegistry::Allocate()` 这类账本计数器）的 `NextId` 从实例成员改成 `static` 成员，**看似**就"进程唯一"了，但在**模块化构建**（Editor / 非 monolithic：每个模块一份 `UnrealEditor-<模块>.dll`）下**无效**——MSVC 的 COMDAT 折叠只在**单个镜像内**合并，内联变量 / `static` 数据成员在**每个引用它的 DLL 各留一份**，于是多个模块各自从 1 开始发号；更糟的是 monolithic Shipping 又会合并成一份 ⇒ **症状随构建配置漂移**（Editor 撞号、Shipping 看似正常），属最难察觉的一类。**正确形状**：计数器定义**出线**到本模块的一个 `.cpp`（推荐该文件的匿名 namespace 变量，带文件前缀防 unity 合并撞名），头里只声明成员函数，结构体按上一条判据**带模块导出宏**——此时判据的另一面自动成立（该类型"有 out-of-line 成员" ⇒ 该带宏）。**导出生效的验收判据 = 多个消费模块链接成功**（未导出必 LNK2019），比查符号表省事。**排查线索**：某个"应当全局唯一"的编号 / 句柄在不同模块间重复时，先查它是不是头内联 `static` / inline 变量，别先怀疑调用方。
- **UHT 把枚举值上方的 `//` 行注释转成 ToolTip 元数据**：与 UMETA 显式 `ToolTip` 同用时 UHT 报 `Metadata key 'ToolTip' first seen ... then ...`——枚举值描述只写 UMETA，值上方不再放行注释。
- **`UDeveloperSettings` 住独立的 `DeveloperSettings` 模块**：头文件路径仍是 `Engine/DeveloperSettings.h`（易误判为 Engine 模块）；Build.cs 缺 `"DeveloperSettings"` 依赖会在链接期报 LNK2019（`__declspec(dllimport)` 符号未解析）。
- **USTRUCT 抽象手法 = 中性默认实现 + `meta=(Hidden)`（禁 `=0` 与 `PURE_VIRTUAL`）**：UHT 为每个 USTRUCT 无条件生成 `TCppStructOps<T>`（构造路径 `new T` 需可默认构造），纯虚基类报 C2259 无法实例化抽象类；而 **`PURE_VIRTUAL` 在 `CHECK_PUREVIRTUALS` 开启时展开为 `=0`、关闭时才是致命错误体（`CoreMiscDefines.h:100-102`）**——同一份代码在 Development 编不过、Shipping 能过（最坏的一类失败）。故策略/条件类基 struct 一律：**默认实现返回中性值 + `meta=(Hidden)`**（picker 按 Hidden 过滤，基类不可选；先例 = 本仓 `FTcsParamValueSource`、TcsTargeting 两份契约、TcsDamage 流程步骤基类）。计划 sketch 写"PURE_VIRTUAL 纯虚"时**不要照抄**。
- **`SetTimerForNextTick` 的"下一 tick" ≠ "下一帧"**：它设 `ExpireTime = InternalTime`，而 `FTimerManager::Tick` 以**严格大于**判到期（`InternalTime > ExpireTime`）——故游戏逻辑期间设置的 next-tick 定时器会在**本帧**的 TimerManager tick 触发（该 tick 位于 `UWorld::Tick` 尾部 `TickObjects` 之前）。想做"帧末之后"的校验必须**逐 tick 轮询观察**（或跨帧多次采样），不能单次延迟假定下一帧（2026-09-11 TCS Task 2 检查点实测踩坑）。
- **Tickable 自 tick 到不了 PrePhysics（泵类设施必须挂帧首委托）**：`FTickableGameObject::TickObjects` 位于 `UWorld::Tick` 尾部（LevelTick.cpp，晚于全部 tick 组与 TimerManager）；帧首挂点是 `FWorldDelegates::OnWorldTickStart`（`UWorld::Tick` 开头无条件广播 `(UWorld*, ELevelTick, float)`，每帧每世界一次，进程级静态委托需自行按 World 过滤）。停用 tickable 子系统自 tick 的正确机制是**重写 `GetTickableTickType()` 返回 `ETickableTickType::Never`**——`UTickableWorldSubsystem::Initialize` 会用该返回值调 `SetTickableTickType`（构造期设置会被重注册覆盖）。
- **ensure 每站点每进程只上报一次（"首次运行才报错/断点"的真因）**：每个 ensure 站点持 `static std::atomic<uint8> bExecuted`，触发时 `exchange(GEnsureResetState)`——值已等于 `GEnsureResetState`（初值 1）时静默返回，既不写日志也不断点。故编辑器会话内**第一次**跑到某 ensure 站点才有完整输出（Error 级约 11 行：ensure 消息 + 4 行 callstack + `EnsureFailed` 重复块），之后重跑同一路径完全静默。相关 CVar：`core.ResetEnsureState`（递增重置状态 → 所有 ensure 站点重新可报，用于复现首次现象）、`core.EnsureBreakEnabled`（默认 true = 附加调试器时断点捕获——即"断点式卡顿"来源）、`core.EnsuresAreErrors`（Error/Warning 级）。**实践结论**：测试装置里"故意触发 ensure"的检查必须**独立成 opt-in 命令**，不混入常规检查命令——否则每次开编辑器首次运行必现红字刷屏 + 断点卡顿（2026-09-16 TCS Task 3 用户实测反馈）。
- **上一条的泛化（2026-09-21 TCS Task 5 用户实测指出，同一错误复犯）：任何"故意触发失败输出"的检查都必须独立成 opt-in 命令，不止 ensure**——包括**故意触发的 Error/Warning 日志**（如"未登记 id → Error 拒绝"这类拒绝面检查）。判据很简单：**常规验收命令的输出应当是"零红字"**，跑完只看 PASS/FAIL 行；任何以"某条 Error 是预期的"为注解的输出都说明该检查放错了命令。反模式（本次实证）：把"未登记链 → 拒绝"的检查放进主命令，用户每次跑验收都看到 `Error: ... 未登记——拒绝起链`，既像真实缺陷、又让"零红字"这一验收信号失效——**用户会来问"这个红字是什么"，而正确做法是它根本不该出现在常规命令里**。命名约定：主命令 `Tcs.Test.<域>`（零红字）/ 拒绝面 `Tcs.Test.<域>.Reject`（自带屏显声明"红字为预期"）。
- **原生 GameplayTag 的三条事实（层级按 `.` 切分且父节点非"显式 tag"、常量名与 tag 文本解耦、两段式注册）已迁出本技能 → `unreal-gameplay-tags`（2026-10-01 迁移；原文为 2026-09-21 源码核实）**。tag 的域划分、命名、声明位置、改名重定向与全部引擎机制事实见该技能的 `references/engine-facts.md` 与 `references/authoring.md`；本节不再保留副本（避免双份载体）。
- **`UE_DECLARE_GAMEPLAY_TAG_EXTERN` 展开为裸 `extern`（无 dllexport）——跨模块引用原生 Tag 变量会 LNK2001**（2026-09-21 TCS Task 6 实测）：引擎宏本体是 `#define UE_DECLARE_GAMEPLAY_TAG_EXTERN(TagName) extern FNativeGameplayTag TagName;`（`NativeGameplayTags.h:31`），**不带 `__declspec(dllexport)`**。故凡"设计意图是供其他模块/宿主使用"的框架 Tag，声明处 MUST 显式加模块导出宏：`extern TCS<模块>_API FNativeGameplayTag Tag_X;`（定义处零改动——定义 TU 见到 dllexport 声明即导出符号，前提是该 TU include 了声明头）。**同一原理适用于任何"公共调用面"的非内联符号**（本次另一例：`FTcsFlowAttributes` 的 `Submit`/`Read` → LNK2019）。判据：该符号**是否被跨模块引用**，不是"现在有没有人用"——设计意图供外部用的，写时就带宏。**tag 专属的声明写法**（手写 `extern <模块>_API FNativeGameplayTag` 的具体形态、常量名逐段对应规则）见 `unreal-gameplay-tags`。
- **unity build 把同模块多个 `.cpp` 合并为一个翻译单元——匿名命名空间的通用符号名会跨文件相撞**（2026-09-18 TCS plan1 Task 6 首编译实证）：同一模块内多个 `.cpp` 各自定义同名 file-local 辅助函数（`MakeLiteralModifier` / `IsClose` 这类）时，UBT 的 unity 合并会把它们放进同一 TU、`namespace {}` 随之合并 → `error C2084: 函数"`anonymous-namespace'::Xxx"已有主体`，并级联 `C2264/C2660`。**症状误导性极强**：报错位置落在**先定义该符号的那个文件**（往往是本次没改的旧文件），照报错方向查会一路查错。实践结论：①同模块内跨 `.cpp` 的 file-local 符号一律带**文件/装置前缀**（`MakeAcceptanceLiteralModifier` 而非 `MakeLiteralModifier`），哪怕当前只有一处定义；②看到 C2084/C2264"已有主体 / 函数定义或声明中有错误"落在"自己这次没改的文件"里，**第一反应应是 unity 合并撞名**，而非该文件本身坏了；③`Private/Testing/` 这类多装置同居一目录的场景最易踩（多个装置各自的便捷件重名）。

**以下为 2026-09-16 从 TAH 卡（MEM-20260821-02 / MEM-20260822-02）迁入的反射与布局事实**（原卡保留环境/流程部分；枚举 `//` 注释与 UMETA ToolTip 冲突一条本已在册，未重复）：

- **UHT 容器限制：`TMap<Key, TArray<Value>>` 不能作 `UPROPERTY`**（嵌套容器作属性值受限）——需包一层 USTRUCT 或改扁平容器。
- **`BlueprintNativeEvent` 规则**：函数**不带 `const`**；UHT 自动生成 `Execute_*`，须在头文件显式声明 `_Implementation`、默认实现留 `.cpp`（UINTERFACE 同规则，缺默认体会在链接期炸）。
- **`uint32` 不能作 `BlueprintReadOnly` 的 `UPROPERTY`**——蓝图暴露的整型用 `int32`（或 `int64`）。
- **`TMap`/`TSet` 元素地址不稳定——扩容即搬移（2026-09-17 TCS Task 4 PIE 实测暴露）**：`TSet`（`TMap` 的底层）元素存在 `TArray<FElementOrFreeListLink<...>>` **连续缓冲**里（`SparseArray.h:499` 的 `DataType Data;`），插入导致扩容时整块搬移——**按值存在 map 里的对象，其地址在后续插入后失效**。实践结论：①"缓存容器/元素指针"类设计必须**经间接层**（`TMap<K, TUniquePtr<V>>`）或改用指针稳定容器，否则缓存指针会悬空（实测症状：装置里缓存 `FTcsAttributeInstance*` 后再插入 32 条，指针不再相等）；②跨插入只保证**按名/按键查回数据未损**，不要写"元素地址稳定"这类论断；③"热路径不重复查找"要靠**对象自持数据**而非缓存指针。
- **`UObject::IsDataValid` 基类默认返回 `NotValidated` 而非 `Valid`（同轮实证，`Obj.cpp:6096`）**：因此 `Super::IsDataValid(Context)` 起步、无错无警的资产返回的是 `NotValidated`——装置若断言 `== Valid` 必然 FAIL，编辑器也会把"已校验通过"显示为"未验证"。实践结论：资产确有校验规则时，在 `IsDataValid` 末尾把 `NotValidated` **提升为 `Valid`**（有错再置 `Invalid`）；警告降级分支判 `Result == Valid` 才成立。
- **编辑器开着时命令行 UBT 编译被 Live Coding 阻断**：报 `Unable to build while Live Coding is active. Exit the editor and game, or press Ctrl+Alt+F11...`——不是代码问题。要么请用户关编辑器再编，要么请其在编辑器内 `Ctrl+Alt+F11` 走 Live Coding（顺带即时生效）。
- **`DECLARE_LOG_CATEGORY_EXTERN` 不带 API 宏不能跨模块链接**——跨模块日志须用独立静态类别或加导出宏（TCS 的 `Public/<模块名>LogChannel.h` + `Private/<模块名>LogChannel.cpp` 配对正是此规避的产物）。
- **用户声明的移动构造会抑制隐式默认构造**（含 `= default` 外联）：含 `TUniquePtr` 成员的类补了移动构造，就必须显式补默认构造。该缺陷**编译不报、首次真实例化才炸**——**编译门只覆盖被实例化的代码**，纯头类的潜伏缺陷靠真实体化（值成员/用例）捕获。
- **模板成员调用不完整类型需先 include 完整定义**（如 `ItemDef->FindFragment<T>()`），否则 `<` 被误解析为小于号。
- **`ENABLE_DRAW_DEBUG` 经 `DrawDebugHelpers.h` 映射为 `UE_ENABLE_DEBUG_DRAWING`**（Development=1 / Shipping=0）；**勿在 Build.cs 强加定义**（触发 C4005 重定义警告）。
- **细节面板可编辑性与 `USTRUCT(BlueprintType)` 无关（2026-09-20 源码核实）**：属性显示/可改由 `PropertyEditorHelpers::ShouldBeVisible` 判定（`PropertyEditorHelpers.cpp:407`）——只看成员自己的 `CPF_Edit`（`EditAnywhere` 等）+ 排除 `InlineEditConditionToggle` 与 `DisableEditOnInstance`；结构类型选择器 `FInstancedStructFilter::IsStructAllowed`（`SInstancedStructPicker.cpp:64`）的过滤条件是 Allowed/Disallowed 元数据、`UUserDefinedStruct`、**`Hidden` 元数据**、BaseStruct 子类、资产引用过滤——两条路径都不读 BlueprintType。**`BlueprintType` 由 UHT 写成结构体元数据（`UhtDefaultSpecifiers.cs:98`），只被蓝图图形 schema 读**（`EdGraphSchema_K2.cpp:1231` 注释原文 "struct needs to be marked as BP type"）：决定能否当蓝图变量/引脚类型、能否提升为变量、Make/Break Struct 节点可用性。真正的两个坑：①成员自己没 `Edit*` → 面板里看不到（"配不了"的常见真因）；②把非 BlueprintType 结构体挂到 `BlueprintReadOnly/BlueprintReadWrite` 属性上 → **UHT 报错** `Type 'X' is not supported by blueprint`（`UhtClass.cs:2203-2210`，UhtScriptStruct/UhtFunction 同款）——是编不过，不是配不了。
- **★ `BlueprintType` 还有一个消费者：Python 绑定生成器——缺它则类型在 `unreal` 模块里整个不存在（2026-10-13 TCS 源码+实测）**：上面那条"只被蓝图 schema 读"**不完整**，实际还有**第二条路**。判据 = `IsScriptExposedStruct`（`PythonScriptPlugin/…/PyGenUtil.cpp:1560-1581`）**沿父链**逐个查 `BlueprintType` 元数据、**任一环有才导出**。⇒ **一个"具体"策略/配置类只写裸 `USTRUCT()` 而基类只写 `USTRUCT(meta=(Hidden))` 时，两者都没有该元数据 ⇒ 该类在 Python 里 `hasattr(unreal, "X")` 为 `False`**（同族先例：`FTcsParamValueSource`/`FTcsParamEnumerableSource` 两个基类都是 `Hidden`，而 `FTcsParamSource_Literal`/`_ParamRef`/`_HostDelegate` 等**具体类全部带 `BlueprintType`** ⇒ 全在脚本层）。
  **★ 三条路的判据各不相同，MUST 逐条核对——"编辑器里能配"推不出"脚本里也能配"**：
  | 消费路 | 判据 | 缺 `BlueprintType` 时 |
  |---|---|---|
  | C++ 面 | 类型系统（`GetPtr<T>()` 等） | 正常 |
  | 编辑器 picker | `Hidden`/`AllowedClasses` 等（**不读 `BlueprintType`**） | **正常**（策划照样选得到） |
  | Python 绑定 | **沿父链查 `BlueprintType`** | **整类不可见** |
  ⇒ 本缺陷的**潜伏性来源**：三条路里只有脚本那条断，故"策划配得出来 + C++ 跑得通"**不构成脚本可用的证据**；**凡给框架加"宿主可配置"的类型，MUST 逐条核对它要出现的每一条路**。
  **⚠ 一条实测的边界（防过度外推）**：**这条判据是 Python 绑定专有的**——UnrealSharp 的 glue 走**另一套** `CanSkipType()`（`UnrealSharpManagedGlue/…/UhtTypeUtilities.cs:34`，**只查 `NoGlue` 元数据、不查 `BlueprintType`**）⇒ 裸 `USTRUCT()` 在 C# 侧**照样导出**（2026-10-13 产物实测：TCS 35 个裸 `USTRUCT()` 全在 `Binaries/Managed/*.dll` 里）。**⇒ 判"某类型脚本侧可不可达"MUST 先问是哪个脚本系统**，别把这条套到 UnrealSharp 上。
- **`TInstancedStruct<T>` 的 `BaseStruct` 元数据由 UHT 自动写入**（`UhtStructProperty.cs:634-635`）：属性上再显式写 `meta=(BaseStruct=...)` 会**报错**（"implicitly set from the TInstancedStruct template argument and should not be explicitly specified"）——策略基类写成 `TInstancedStruct<FTcsXxxStrategyBase>` 即得"只列子类"的选择器（是否列出基类自身由 `bExcludeBaseStruct` 控制）。无公共基类的 `TArray<FInstancedStruct>` 会列出全部反射结构体（选择器自带搜索框可按名过滤）；要收窄可用属性元数据 `AllowedClasses` / `GetAllowedClasses`（`SInstancedStructPicker.cpp:321/361`），代价是新增类型要同步维护白名单。
- **`FInstancedStruct::GetPtr<T>()` 会类型校验，但「双模板参数重载」在 Shipping 下不校验**（2026-09-30 TCS 源码核实）：单参数版走 `UE::StructUtils::GetStructPtr<T>`（`StructUtils.h:52-62`）——`StructMemory == nullptr`（空载荷）**或** `ScriptStruct` 既非 `T` 亦非其子类时**返回 `nullptr`** ⇒ 一个 `if (!Ptr)` 判据即可同时覆盖"载荷缺失"与"类型不符"两种降级（引擎注释自述 "or nullptr if cast is not valid"）。**⚠️ 双模板参数重载 `GetPtr<T, BaseStructT>(…)`（`StructUtils.h:66-89`）是陷阱**：`WITH_EDITOR || !UE_BUILD_SHIPPING` 下走 `ensureAlwaysMsgf` 校验并回落 `nullptr`，但 **Shipping 走 `#else` 直接 `return ((T*)StructMemory);`——完全不校验**（源码注释自认 "this may crash in shipping!"）⇒ **同一份代码编辑器里安全、Shipping 里类型混淆，编译查不出来**。**纪律**：取 `FInstancedStruct` 内层一律用单参数 `GetPtr<T>()` / `GetMutablePtr<T>()`（双参数形式本仓与 LAC 全库零使用）。另注 `Get<T>()` 系（`GetStructRef`，`:36-48`）类型不符时是**报错后仍返回引用**（无 `nullptr` 语义）——热路径的降级判据不要用它。

- **复制安全速查（2026-09-20 源码核验，详见 `Documents/combat-system-design/2026-09-20-replication-posture-research.md`）**：①`FInstancedStruct` **有原生复制**（StructUtils `NetSerialize`；经典路径用内层 struct 的 `FRepLayout`，Iris 有 `FInstancedStructNetSerializer`）——但**内层 struct 是否可复制 UHT 查不了**，需自带校验器；②**`TFunction` 做 `UPROPERTY` 是 UHT 编译错误**（`UhtSession.cs:2645`）→ 回调绝不可留在要过网的结构里（非 UPROPERTY 则可留但永不过网）；③**`TMap`/`TSet` 结构上不可复制**（UHT 报错；运行期只打 Error 不写数据），`TMap<K,TArray<V>>` 连 UPROPERTY 声明都非法；④通道：追加型结果流 → `FFastArraySerializer`、低频事件 → RPC（不可靠 Multicast 每次 net update 限 2 条、可靠溢出断连）、复制属性 = 状态语义；⑤PushModel 默认关（仅 Editor target 默认开），**Iris 下经典 PushModel 句柄被禁用**；5.8 默认仍走经典复制（`net.Iris.UseIrisReplication=0`），ReplicationGraph 与 Iris 互斥。

- **全项目头文件名必须唯一——UHT 硬门槛，与模块无关（2026-09-21 TCS Task 5 编译实证）**：两个不同模块各有一个 `TcsEntityQuery.h`（TcsEffect 的契约头 + TcsIntegration 的实现头）时，UHT 直接报
  `Two headers with the same name is not allowed. 'A\Entity\TcsEntityQuery.h' conflicts with 'B\Host\TcsEntityQuery.h'`，**编译在 UHT 阶段即失败**（不是 include 路径歧义、不是链接问题——是 UHT 的全局头名注册表去重）。实践结论：跨模块"契约头 vs 实现头"的命名方案必须**文件名也不同**（本仓定为契约 `TcsEntityQuery.h` / 实现 `TcsPieEntityQuery.h`），不能靠"同名不同目录"规避。同理适用于 UCLASS 类名（`UTcsEntityQuery` 被 UINTERFACE 的 U 类占用 → 实现类必须改名）。

- **UHT 按"去前缀后的引擎名"判重：`U` 类与 `F` 结构体同名即冲突（2026-10-04 TCS Task 2.5 编译实证）**：给 Def 资产类起名 `UTcsEffectTriggerDef`，而同模块已有数据 struct `FTcsEffectTriggerDef` 时，UHT 直接报
  `Error: Class 'UTcsEffectTriggerDef' shares engine name 'TcsEffectTriggerDef' with struct 'FTcsEffectTriggerDef'`，**UHT 阶段失败（不是编译期）**。它与上一条"头文件名唯一"是**两条独立门槛**——同名不同前缀的类/结构体照样撞。**判据**：新反射类型名去掉 `U`/`A`/`F`/`E`/`I`/`T` 前缀后，是否与**任何已存在的反射类型**同名。**处置优先级**：①给更"外围"的那个改名（资产载体加 `Asset` 后缀，本仓 `UTcsEffectTriggerDefAsset`；数据侧可用更长的名字，引擎先例 `FTcsAttrModOperandDef`）；②**MUST NOT** 反过来改名**已交付的公开类型**（会被规格/资产/装置共同引用，回归面最大）。配套约定：Def 资产命名标准默认 `<Family>Def`，但该名字被同族数据类型占用时资产类加 `Asset` 后缀（本仓已写入 `openspec/project.md`）。

- **`UPrimaryDataAsset` 子类持"非 BlueprintType 结构体"字段时不能加 `BlueprintReadOnly`**（2026-09-21 TCS Task 5 编译实证）：`UCLASS(BlueprintType)` 上的 `BlueprintReadOnly` 属性要求其类型可蓝图化，UHT 报
  `Type 'FTcsEffectChain' is not supported by blueprint. Class: UTcsEffectChainDef Property: Chain`（`UhtClass.cs:2203-2210` 同款）。**修法是去掉该属性的 `BlueprintReadOnly`，保留 `EditAnywhere`**——细节面板可编辑性只看 `CPF_Edit`，与 BlueprintType 无关（见上一条 2026-09-20 核实），故策划侧零损失；给下游结构补 `BlueprintType` 反而是更重的改动（会影响该结构全部消费方）。

- **运行时注册组件会触发 `BeginPlay`——前提是"所属 Actor 已开始 BeginPlay"（2026-09-21 源码核实）**：`UActorComponent::RegisterComponentWithWorld` 在"游戏世界 + 有 Owner"分支转 `AActor::HandleRegisterComponentWithWorld`（`ActorComponent.cpp:2052`），后者判 `HasActorBegunPlay() || IsActorBeginningPlay()`（`Actor.cpp:6429`）为真才调 `Component->BeginPlay()`（`:6449`）。故装置/宿主在 PIE 运行期 `NewObject` + `AddInstanceComponent` + `RegisterComponent` 的组件**会正常走注册路径**（可用来做装置夹具）；但若在 Actor 尚未 BeginPlay 前注册，则 BeginPlay 推迟到 Actor 自己的时机——装置里"注册后立刻断言句柄有效"的写法只在世界已开跑时成立。

- **跨模块用类型 MUST 自己声明依赖——传递依赖只给头文件路径、不给导入库**（2026-10-04 TCS R5 Task 1 链接实证）：宿主模块 `TcsDev` include 并用 `TcsState` 的 `UTcsBuffDefAsset`（`StaticClass()->GetClassPathName()` + `IsDataValid`）时，只靠 `TcsIntegration → TcsState` 的 public 依赖**能编译过**（UBT 把传递依赖的 Public 目录加进了 include 路径），但**链接期失败**：`LNK2019: unresolved external symbol Z_Construct_UClass_UTcsBuffDefAsset` + `LNK1120`（UHT 生成物的符号在 TcsState 的导入库里，而该库没被链进来）。**判据**：`#include "<模块>/…"` 能过 ≠ 依赖已声明——**凡直接使用某模块的类型（尤其取 `StaticClass()` / 任何反射符号）者，MUST 在自己的 `Build.cs` 里写上该模块**。**排查线索**：LNK2019 指向 `Z_Construct_UClass_*` / `Z_Construct_UScriptStruct_*` 这类 UHT 符号、而编译无误时，第一反应是"缺一条模块依赖"，不是"导出宏没加"——导出宏缺失的症状同样是 LNK2019，但那是**本模块自己**的类型没带宏（见上文两条），此处是**别人的模块压根没链**。

- **非反射的纯 C++ 类型不能作 `UPROPERTY` ⇒ 若你为此"刻意不写 `UPROPERTY`"，那字段就是「假字段」（2026-10-09 TCS R6 Task 4 实证）**：`FTcsSourceHandle` 是裸 `struct`（无 `USTRUCT`），故 `USTRUCT(BlueprintType)` 里想放它**只能不写 `UPROPERTY`**（写了 UHT 报 `Unable to find 'class' … with name 'FTcsSourceHandle'`，本仓 2026-09-23 已踩过）。**但我当时只解决了"编译过"，没意识到后果**：不写 `UPROPERTY` 的成员**既不进细节面板、也不进资产序列化**，只活在内存里 ⇒ 它在 Def 型结构上是个**假字段**（看起来"定义自带这个值"，实际作者配不了、存档存不下）。**检测手法（比读头文件可靠）**：查 UHT 产物 `Intermediate/Build/<平台>/<目标>/Inc/<模块>/UHT/<类型>.gen.cpp` 里的 `NewProp_<字段名>_MetaData[]` 列表——**列出来的才是真反射字段**；头文件里"刻意未标注"的成员在产物中**完全不存在**（本轮实测：`FTcsNumericParamModifier` 反射属性 7 项，`NewProp_Source` 命中 **0**）。**判据**：一个 Def / 配置型类型上的字段 **MUST 是"作者可配 + 会被序列化"的**；若某值**因实例而异**（来源、归属、句柄、代际 id 这类），它**属实例不属 Def** ⇒ **过形参**，MUST NOT 住 Def 类型（`MakeFromDef(Row, Operand, InSource)` 的 `InSource` 就是这样：形参，不是字段）。**反面自检**：给某字段写注释解释"为何不是 `UPROPERTY`"时，先假定**这个字段本身不该存在**。
  - 同族机制：**引擎自己也有这个分层**——`FGameplayTagQuery` 这类"运行期算出来的字节流"是 `USTRUCT` 且属性标 `Category = Hidden`（可序列化、编辑器隐藏）；而**纯 C++ 值类型**则连序列化都没有。两者别混：前者"隐藏但存得下"，后者"根本存不下"。

## 个人 Harness 纪律（本技能是 Unreal 任务的必经加载位，故在此复述）

条款本体住 `~/.agents/AGENTS.md`「个人 Harness 工作流」，但**该文件不在会话自动注入路径上**（2026-09-16 实证：连续三度漏调 `harness-router`、漏做回答后判定）——故由本技能在场提醒：

- **任何实质性任务开始时，先调用 `harness-router` 技能**，再探索文件或提出澄清问题；任务类型中途切换（如设计讨论 → Unreal 开发）需为新类型重跑。
- **每次最终回答前做「回答后 TAH 判定」自检**：命中触发条件（产出交付物 / 失败后重试成功 / 用户纠正了 agent 判断 / 高影响决策 / 长任务将尽且存在未关闭检查点）→ 加载 `harness-retro` 并**用 `ask_user_question` 提议**（纯文本提议会被自动轮湮没）；同时检查检查点纪律（约每 5 轮实质交流或 `checkpoint: true` 边界）。未命中则静默跳过，不提及。
- **记忆写入只走 `harness-retro` 门控**，绝不自动写卡；载体判据（2026-10-01 扩为三载体）：**引擎机制事实与跨模块通用原理**入本技能、**专属横切体系的规范与机制事实**入其专属技能（如 GameplayTag → `unreal-gameplay-tags`）、**美学/格式约定**入 `unreal-cpp-style`、**事件教训**入 TAH 卡（见 MEM-20260910-02）。判据一句话：**同一主题只允许一个载体，别的地方放指针。**

## 适用时机

- 任何 Unreal 开发任务开始时加载本技能，按上述纪律推进；本技能只承载执行哲学，编译/风格/UnrealSharp 细节走分工技能。
