# 引擎判据与证据入口

以下为 TCS 在 2026-09 至 10 的构建、PIE 和源码记录，包含 MEM-20260821-02 / MEM-20260822-02 的机制结论。跨版本复用时以目标代码与实测为准。

## 链接、模块和实例化

- 公共非内联符号与反射类型跨 DLL 使用时导出宏取模块名大写加 `_API`。`TcsCore` 对应 `TCSCORE_API`。全内联且无 UHT 产物的值类型不加，避免消费方导入本模块从未实例化的符号（`FTcsSourceHandle`，2026-09-16）。跨模块日志也要导出或用各自静态类别。原生标签看 `unreal-gameplay-tags`，`NativeGameplayTags.h:31` 的裸 extern 不负责导出。
- 游戏模块直接使用别的模块类型时在自己的 Build.cs 声明依赖。LNK2019 指向 `Z_Construct_*` 而 include 已通过，查导入库及直接依赖（TCS R5 Task 1，2026-10-04）。`Engine/DeveloperSettings.h` 属于 `DeveloperSettings` 模块。
- 进程唯一计数器放单一 `.cpp` 实体并导出访问点。Editor 模块化构建下头内联 static 可在不同 DLL 各持一份，monolithic 可能掩盖撞号。跨模块验证链接及编号互异（R5 Task 0）。
- Unity 合并时匿名 namespace 也可能撞名。内部符号加文件或装置前缀。C2084 / C2264 / C2660 落在旧文件时查同模块重名（2026-09-18）。
- 移动构造会抑制隐式默认构造，需默认构造时显式提供并验证实际实例化。模板成员调用前包含完整定义。`DrawDebugHelpers.h` 已映射 `ENABLE_DRAW_DEBUG` 到 `UE_ENABLE_DEBUG_DRAWING`，避免 Build.cs 重定义触发 C4005。

## UHT、反射和数据定义

- 反射类型需核对去前缀后的引擎名。类和结构体也会撞名（`UTcsEffectTriggerDef` 与 `FTcsEffectTriggerDef`，2026-10-04）。保持已交付公开类型，调整外围名字。默认 `<Family>Def` 被占用时给资产类加 `Asset`。同名头跨模块亦有 UHT 风险，用 `lint` 比较选定文件集。
- USTRUCT 需允许 `TCppStructOps<T>` 默认构造。抽象策略基类采用中性实现与 `meta=(Hidden)`，避免 `=0` 和 `PURE_VIRTUAL` 随 `CHECK_PUREVIRTUALS` 改变含义（`CoreMiscDefines.h:100-102`）。
- 既有接口的 `BlueprintNativeEvent` 采用非 const 声明，显式声明 `_Implementation` 并在实现文件给默认体，调用接口核对生成的 `Execute_*`。蓝图整型用 `int32` 或 `int64`。枚举值注释与 UMETA 的冲突见 `unreal-cpp-style`。
- 策划配置看成员 `CPF_Edit`、`InlineEditConditionToggle`、`DisableEditOnInstance`（`PropertyEditorHelpers.cpp:407`）。结构选择器看 Hidden、基类与允许列表（`SInstancedStructPicker.cpp:64/321/361`）。只需编辑的非蓝图结构属性可保留 `EditAnywhere`、去掉 `BlueprintReadOnly`。
- 暴露给蓝图需核对 `BlueprintType`（`UhtDefaultSpecifiers.cs:98`、`EdGraphSchema_K2.cpp:1231`、`UhtClass.cs:2203-2210`）。Python 的 `IsScriptExposedStruct` 沿父链查该标记（`PyGenUtil.cpp:1560-1581`）。UnrealSharp 的 `CanSkipType` 看 `NoGlue`（`UhtTypeUtilities.cs:34`，2026-10-13）。分别验证编辑器、C++、蓝图、Python 与 C# 的实际消费面。
- `TInstancedStruct<T>` 的 BaseStruct 由 UHT 自动设置（`UhtStructProperty.cs:634-635`），不重复标注。`bExcludeBaseStruct` 管基类自身。无共同基类时可用 `AllowedClasses` 或 `GetAllowedClasses` 收窄范围，新增类型需维护名单。
- Def 字段须可配置并可序列化。纯 C++ 成员缺反射时核对 `Intermediate/Build/<平台>/<目标>/Inc/<模块>/UHT/<类型>.gen.cpp` 的 `NewProp_<字段名>_MetaData` 与实际存取路径。来源、句柄、代际 ID 等实例值用形参传入，勿为通过编译去掉 UPROPERTY 后仍视作配置。隐藏但持久化的字段另判（`FGameplayTagQuery`，2026-10-09）。

## 生命周期与运行期

- `SetTimerForNextTick` 可能在当前帧稍后的 TimerManager tick 触发。需要跨帧证据时逐 tick 采样（2026-09-11）。`TickObjects` 在 `UWorld::Tick` 尾部，PrePhysics 前的泵可挂 `FWorldDelegates::OnWorldTickStart` 并按 World 过滤。禁用子系统自 tick 需覆盖 `GetTickableTickType()` 返回 `Never`，初始化可能重注册（`LevelTick.cpp`）。
- 运行中注册组件后能否立即观察 BeginPlay 取决于游戏世界与 Owner 的 `HasActorBegunPlay() || IsActorBeginningPlay()`（`ActorComponent.cpp:2052`、`Actor.cpp:6429/6449`，2026-09-21）。
- TMap / TSet 扩容会移动按值存储的对象（`SparseArray.h:499`，2026-09-17）。跨插入按键查回或经 `TUniquePtr` 间接持有，热路径优先让对象自持数据。
- 读取 `FInstancedStruct` 用单参数 `GetPtr<T>()` 或 `GetMutablePtr<T>()`，处理空指针。双参数重载在 Shipping 下可能跳过类型校验，`Get<T>()` 没有空指针降级（`StructUtils.h:36-89`，2026-09-30）。
- `Super::IsDataValid` 可返回 `NotValidated`（`Obj.cpp:6096`）。确有规则执行且通过时提升为 `Valid`，不要覆盖已有 `Invalid`。

## 复制

2026-09-20 依据 `Documents/combat-system-design/2026-09-20-replication-posture-research.md`。`FInstancedStruct` 可走经典 NetSerialize / FRepLayout 或 Iris 的 FInstancedStructNetSerializer，内层类型仍需校验。TFunction 不做 UPROPERTY（`UhtSession.cs:2645`），TMap / TSet 避免直接属性复制，嵌套容器用反射结构包装或扁平化。

追加流考虑 FFastArraySerializer，状态用复制属性，低频事件用 RPC。注意不可靠 Multicast 每次 net update 的两次上限和可靠队列溢出。5.8 实测默认经典复制（`net.Iris.UseIrisReplication=0`），核对目标的 PushModel 开关及 Iris 兼容性。Iris 不用经典 PushModel 句柄，与 ReplicationGraph 互斥。
