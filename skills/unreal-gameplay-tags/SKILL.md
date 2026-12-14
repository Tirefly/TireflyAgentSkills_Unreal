---
name: unreal-gameplay-tags
description: 设计或审查 GameplayTag 词表、增删改名、原生声明、ini 重定向、GAS 约定或排查加载与跨模块链接时使用。Use when reviewing Unreal Gameplay Tags, UE_DEFINE_GAMEPLAY_TAG, FNativeGameplayTag, GameplayTagRedirects, GameplayCue or tag lookup timing.
---

# Unreal Gameplay Tags

本机证据基于 UE 5.8.0，Release-5.8，CL 55116800。跨版本引用时核对目标源码。先查项目注册表，缺失时向用户说明所需根、消费角色和声明方，不凭代码猜词表。按使用时机选择声明位置。项目契约冲突先列明出处和影响，待裁决。

- 新根、层级或验证词 → [按消费角色分域](references/taxonomy.md)
- Native、ini、DataTable、Restricted 或改名 → [声明与重定向](references/authoring.md)
- 运行期查询、父节点、缓存、加载时机或链接错误 → [引擎证据](references/engine-facts.md)
- GameplayCue、翻译与显示 → [GAS 兼容](references/gas-conventions.md)
- 合规与验收 → [变更边界](references/governance.md) 和 [只读检查](scripts/Validate-GameplayTags.ps1)
