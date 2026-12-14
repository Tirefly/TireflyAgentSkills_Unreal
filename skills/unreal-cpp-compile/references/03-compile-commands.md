# 调用与排障

核对 计划器（仓根 `scripts/ue_contracts.py`） 的每组参数，再按顺序执行，失败即停。PowerShell 将首项作为程序、其余项作为参数数组，调用 `& $exe @argv` 后立即取 `$LASTEXITCODE`。不要把路径拼进命令字符串。

- 受限写入时检查所需目录权限，`--log` 指定可写文件。2026-08 至 09 的 LAC / TNS 环境中仅重定向日志有时仍缺权限。记录实际失败路径，只申请必要范围。
- 需要预备构建环境可选 `Engine/Build/BatchFiles/Build.bat`。互斥冲突看 `-WaitMutex`，详细信息用 `-verbose`，XGE 或缓存问题按需排查 `-noxge`、`-noubtmakefiles`。
- 找首个相关错误并定位模块。C1083 缺生成头查 UHT 和项目刷新，C2039 查版本及 API，LNK2019 查直接依赖与导出宏，见 [跨模块约束](../../unreal-development-workflow/references/engine-notes.md)。Live Coding 占用时与用户协调关闭编辑器或在编辑器内编译。
- 有中间产物损坏证据时再考虑 `-rebuild`。清理可能删除文件，获批后才用 `-clean`，清理后重新规划刷新和构建。
