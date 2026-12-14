# TireflyAgentSkills_Unreal

Windows 各机运行 `InstallUserSkillLinks.bat` 建立用户级链接。保留现有同名目录并核对来源。规则按技能入口分发，项目版本和经确认的业务约束优先。

## 仓库检查

从仓根运行下列命令，需要 Git、Python 3.10+、PowerShell 7、Node.js 20+ 及 `yaml` 2.x 模块（可使用本机 DSH 自带版本或按 CI 设置 NODE_PATH）。

```sh
node scripts/check.mjs
node --test tests/check.test.mjs
python -B -X utf8 -m unittest discover -s tests -v
```

[工程辅助](scripts/ue_contracts.py) 提供参数计划、源码提示、日志对照和资料检索。[词表校验](skills/unreal-gameplay-tags/scripts/Validate-GameplayTags.ps1) 扫描显式声明。工程编译、编辑器行为和资产加载仍须在目标项目验证。
