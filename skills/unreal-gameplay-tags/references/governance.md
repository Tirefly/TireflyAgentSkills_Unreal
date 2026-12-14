# 变更边界与验收

在技能目录运行 `pwsh -File scripts/Validate-GameplayTags.ps1 -ProjectRoot <项目根> -Roots FlowKey,FlowTemplate,Probe`，根清单取自项目注册表。脚本只读，见[参数与诊断](../scripts/Validate-GameplayTags.ps1)。

## 人工复核

- 按[消费角色](taxonomy.md)核对根名、职责、DevComment 与退役条件。命名检查只识别字符和首字母，不推断单词边界。
- 按[声明时机](authoring.md)核对模块导出与非 Shipping 条件。扫描仅覆盖配置和源文件中可识别的单行写法。DataTable、宏间接生成、资产引用、历史声明所属文件和自定义设置需另查。
- 对照显式词表排除隐式父节点误命中。启动期间和热路径按[引擎证据](engine-facts.md)核对查询时机与缓存。

## 改名与退役

根增删、层级改名、既有词文本变更、批量退役 Probe 或调整声明分类，先按项目契约提案审批。既有域新增单词、补注释、或确认无引用后删单词通常免提案。删除仍须明确授权。

改名前在原声明所属配置登记直达最终名称的重定向。删除前启用 `WarnOnInvalidTags`。同步声明、手写引用、生成常量及其使用点，重存受影响资产，执行全内容加载，核对 `LogGameplayTags` 无残留告警，并同步注册表与契约。未实际加载时列明待验项。

验证提案归档后才能退役验证词。一起核对装置代码、命令、资产和文档中的使用点。
