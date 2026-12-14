# 构建取舍

`Editor` 用于编辑器开发、调试或预览，`Game` 用于独立运行、性能测试或发布。两者都要时用 `Both`。计划器针对常规 Win64 安装版目标，特殊目标以项目 `Target.cs` 和本机引擎支持为准。

一般迭代用默认配置，调游戏模块推荐 `DebugGame`，跟进引擎内部用 `Debug`。`Shipping` 留给最终发布，不把构建请求当作发布授权。

`--change` 描述真实改动。新建头文件、源文件或模块文件选 `added`，已有模块依赖或目标模块列表改动选 `dependencies` 或 `target-modules`，项目描述里的模块和插件改动选 `modules` 或 `plugins`。首次生成、换引擎、清理后分别选 `first`、`engine-switch`、`cleaned`。仅已有源码内容变化且已有工程文件才选 `body`。多项变化中任一需要刷新即可。
