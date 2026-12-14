---
name: unreal-state-tree
description: 创建、扩展、调试或升级 StateTree 和 GameplayStateTree，核对 UE 5.x 执行、绑定及宿主行为。Use when editing StateTree assets, nodes, events, bindings or integrations, debugging traces or migrating between Unreal versions.
---

# StateTree

版本基线为 UE 5.8.0 (Release-5.8, CL 55116800)。以当前引擎源码为准，API 用全名。标记 `[UE 5.x+]` 表示新增，`[仅 <5.x]` 表示旧行为，`[5.8 变更]` 指本版差异。判定弃用看 `UE_DEPRECATED`。未证实的结论标明并列入开放问题。调研报告编号供溯源，分发版以文内源码路径为据。

- 行为与数据见 [执行与转换](references/runtime-execution.md)、[资产与编译产物](references/assets-types.md)、[实例内存与并发](references/instance-data.md)。
- 写节点查 [扩展方法](references/customization-guide.md) 和 [节点契约](references/nodes-builtin.md)，数据流查 [PropertyRef 与绑定](references/property-bindings.md)、[事件与异步](references/events-async.md)。
- 接入查 [GameplayStateTree、组件与 BT](references/gameplay-state-tree.md)、[Mass 等宿主](references/integrations.md) 或 [编辑器与编译](references/editor.md)。
- 排查见 [Trace 与调试](references/debugging-trace.md)、[已知风险](references/pitfalls.md)。升级先核对 [版本差异](references/version-deltas.md) 与新源码，同步受影响的标记。

在技能仓根用 分节检索（仓根 `scripts/ue_contracts.py`） 定位相关行段，例如 `python -B -X utf8 scripts/ue_contracts.py find FStateTreePropertyRef`。
