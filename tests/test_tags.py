import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/unreal-gameplay-tags/scripts/Validate-GameplayTags.ps1'
LIST = '[/Script/GameplayTags.GameplayTagsList]\n'
SETTINGS = '[/Script/GameplayTags.GameplayTagsSettings]\n'


def item(name):
    return f'+GameplayTagList=(Tag="{name}",DevComment="item")\n'


def move(old, new):
    return f'+GameplayTagRedirects=(OldTagName="{old}",NewTagName="{new}")\n'


class TagScan(unittest.TestCase):
    def scan(self, tags, main="", native="", status=1):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "Config/Tags").mkdir(parents=True)
            (root / "Config/Tags/Items.ini").write_text(tags, encoding="utf8")
            (root / "Config/DefaultGameplayTags.ini").write_text(main, encoding="utf8")
            (root / "Source").mkdir()
            (root / "Source/Test.cpp").write_text(native, encoding="utf8")
            cmd = ["pwsh", "-NoProfile", "-File", str(SCRIPT), "-ProjectRoot", str(root),
                   "-Roots", "Item,FlowKey,Probe"]
            result = subprocess.run(cmd, capture_output=True, encoding="utf8")
            self.assertEqual(result.returncode, status, result.stderr + result.stdout)
            return result.stdout

    def test_valid_with_commas(self):
        self.scan(LIST + item("Item.Ration") + move("Item.Snack", "Item.Ration"),
                  SETTINGS + item("Probe.Flow.Timeout"), status=0)

    def test_malformed_and_duplicate(self):
        out = self.scan(LIST + "".join(item(n) for n in [
            "Item.Snack", "Item.probe", "Item.Probe.X", "Item.hit_count", "Item.Temp.One",
            "Item.A.B.C.D", "Undeclared", "Item..A", "Item.中文", "Item.A A"]),
            native='UE_DEFINE_GAMEPLAY_TAG(Tag_Item_Snack, "Item.Snack");')
        for code in ("D1-", "D2-", "D3-", "D4-", "D5-", "D6-", "D7-", "D8-", "A5-"):
            self.assertIn(code, out)

    def test_segment_boundaries_and_comments(self):
        out = self.scan(LIST + item("Item.A"),
                        native='// UE_DEFINE_GAMEPLAY_TAG(Tag_Item_A, "Item.A");\n'
                               'UE_DEFINE_GAMEPLAY_TAG(Tag_FlowKeyCost, "FlowKey.Cost");', status=0)
        self.assertIn("A3-", out)

    def test_redirects_across_files(self):
        out = self.scan(SETTINGS + item("Item.New") + move("Item.A", "Item.B") +
                        move("Item.No", ""), SETTINGS + move("Item.A", "Item.New") +
                        move("Item.B", "Item.New"))
        for code in ("R1-", "R2-", "R3-", "R4-"):
            self.assertIn(code, out)

    def test_no_input(self):
        self.scan("", status=2)
