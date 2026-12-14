"""Run against fixtures only. No UE install, launcher, registry edits or editor required."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import ue_contracts as ue


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def make(self, name: str, data: str = "") -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.encode("utf-8"))
        return path


class BuildTests(Fixture):
    def setUp(self):
        super().setUp()
        self.project = self.make("Demo & Test/Demo.uproject", '{"EngineAssociation":"5.8"}')
        self.make("Demo & Test/Source/Main/Main.Build.cs")
        (self.project.parent / "Intermediate").mkdir()
        self.ubt = self.make("UE_5.8/" + ue.UBT.as_posix())

    def plan(self, target="Editor", change="body", **kw):
        return ue.BuildPlan(self.project, target, change, engines=self.root, **kw).commands()

    def test_one_argv_element_per_path_and_editor_before_game(self):
        commands = self.plan(target="Both", log=self.root / "test & log.txt")
        self.assertEqual([c[1] for c in commands], ["DemoEditor", "Demo"])
        self.assertEqual(commands[0], [str(self.ubt), "DemoEditor", "Win64", "Development",
                                      f"-Project={self.project}", "-rocket", "-progress",
                                      f"-Log={self.root / 'test & log.txt'}"])

    def test_refresh_reasons(self):
        for change in ("first", "added", "dependencies", "target-modules", "modules", "plugins",
                       "engine-switch", "cleaned"):
            with self.subTest(change=change):
                refresh, build = self.plan(change=change, config="DebugGame")
                self.assertEqual(refresh[1:], ["-projectfiles", f"-project={self.project}",
                                               "-game", "-rocket", "-progress"])
                self.assertEqual(build[3], "DebugGame")
        self.project = self.make("Fresh/Game.uproject", '{"EngineAssociation":"5.8"}')
        self.make("Fresh/Plugins/Example/Source/Main/a.cpp")
        self.assertEqual(self.plan()[0][1], "-projectfiles")

    def test_reject_invalid_inputs_and_caches(self):
        for args in (dict(target=""), dict(config="Other"), dict(change="unknown"),
                     dict(guid_engine=self.root)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.plan(**args)
        self.make("Demo & Test/Intermediate/TargetInfo.json", '{"EngineAssociation":"5.8"}')
        for bad in ("{}", "null", "bad", '{"EngineAssociation": "../5.8"}', '{"EngineAssociation":"5.7"}'):
            self.project.write_bytes(bad.encode())
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.plan()

    def test_guid_needs_mapping_or_confirmed_path(self):
        guid = "{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}"
        self.project.write_bytes(json.dumps({"EngineAssociation": guid}).encode())
        with patch.object(ue, "registered_engine", side_effect=ValueError("unregistered")) as reg:
            with self.assertRaisesRegex(ValueError, "unregistered"):
                self.plan()
            reg.assert_called_once_with(guid)
            self.assertEqual(self.plan(guid_engine=self.root / "UE_5.8")[0][0], str(self.ubt))

    def test_no_native_or_ambiguous_target(self):
        self.project = self.make("BP/BP.uproject", '{"EngineAssociation":"5.8"}')
        with self.assertRaisesRegex(ValueError, "原生源码"):
            self.plan()
        cmd = [sys.executable, "-B", str(Path(ue.__file__)), "plan", str(self.project), "--change", "body"]
        result = subprocess.run(cmd, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"--target", result.stderr)


class SourceChecks(Fixture):
    def test_lexical_boundaries(self):
        header = self.make("Public/Unit.h", '#include "CoreMinimal.h"\n#include "Unit.generated.h"\n')
        cpp = self.make("Private/Unit.cpp", '\tauto a = 0;\n\t/**\n\t * 说明\n\t */\n// #pragma region\n')
        cs = self.make("Script/Unit.cs", '    partial class Sample {}\n')
        self.assertEqual(ue.lint([header, cpp, cs]), [])
        for name, bad, reason in [
            ("Bad.h", '#include "Other.generated.h"\n', "generated.h"),
            ("Bad.h", '#include "Bad.generated.h"\n#include "Next.h"\n', "generated.h"),
            ("Unit.cpp", "\t#pragma region A\n", "region"),
            ("Unit.cpp", "\t#pragma endregion\n", "region"),
            ("Unit.Build.cs", "    value\n", "缩进"),
            ("Script/Bad.cs", "\ufeff//\n", "BOM"),
            ("Bad.cpp", "//\r\n", "LF"),
            ("Intermediate/UnrealSharp/UHT/Bad.generated.cs", "", "生成文件"),
        ]:
            with self.subTest(name=name, reason=reason):
                self.assertIn(reason, "\n".join(ue.lint([self.make(name, bad)])))
        self.assertIn("重名", "\n".join(ue.lint([header, self.make("Other/unit.h")])))

    def test_pie_deltas_verify_actual_repeat_not_wall_clock(self):
        before = "old [FAIL]\n"
        first = before + "check [PASS] 1\n[10:00] [复现性摘要]|OK|\n"
        a = self.make("old.log", before)
        b = self.make("first.log", first)
        c = self.make("repeat.log", first + "[PASS] 3\n[10:21] [复现性摘要]|OK|\n")
        self.assertEqual(ue.compare_pie(a, b, c), (1, 1))
        for data in ("reset", first, first + "[复现性摘要]|different|",
                     first + "[FAIL]\n[复现性摘要]|OK|", first + "[复现性摘要]|OK|\n" * 2):
            with self.subTest(data=data), self.assertRaises(ValueError):
                ue.compare_pie(a, b, self.make("repeat.log", data))


class ReferenceChecks(Fixture):
    def test_literal_section_ranges_ignore_sample_headings(self):
        self.make("skills/demo/references/example.md",
                  "# Title\n## One\n```cpp\n## Example\n```\nFType::Method\n## Two\nunrelated\n")
        self.assertEqual(ue.find("ftype::method", self.root / "skills"),
                         ["skills/demo/references/example.md:2-6 ## One"])

    def test_unrealsharp_uat_examples_load_the_command_module(self):
        folder = ue.SKILLS / "unrealsharp-agent-skill/references"
        count = 0
        for example in folder.glob("*.md"):
            text = example.read_text("utf-8").replace("`\n", " ")
            for line in text.splitlines():
                if not re.search(r'RunUAT\.bat["\x27]?\s+Build(?:UserSolution|EmitLoadOrder)\b', line):
                    continue
                count += 1
                with self.subTest(example=example.name):
                    self.assertRegex(line, r" -(?:ScriptDir|ScriptsForProject)=")
                    if " BuildEmitLoadOrder " in line:
                        self.assertIn(" -SolutionDirectory=", line)
        self.assertGreater(count, 0)

    def test_statetree_evidence_shares_one_release(self):
        package = ue.SKILLS / "unreal-state-tree"
        release = re.compile(r"UE \d+\.\d+\.\d+ \(Release-[\d.]+, CL \d+\)")
        entries = [package / "SKILL.md", *sorted((package / "references").glob("*.md"))]
        self.assertGreater(len(entries), 1)
        baseline = release.search(entries[0].read_text("utf-8")[:2000])[0]
        for f in entries[1:]:
            with self.subTest(f=f.name):
                text = f.read_text("utf-8")
                self.assertIn(baseline, text[:500])
                self.assertRegex(text, r"(?m)^## .*开放问题")


if __name__ == "__main__":
    unittest.main()
