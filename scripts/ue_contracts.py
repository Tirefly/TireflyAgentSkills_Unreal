"""Read-only UE project checks and reference lookup. Never launches Unreal."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys


SKILLS = Path(__file__).resolve().parents[1] / "skills"
ENGINES = Path(r"E:\UnrealEngine")
UBT = Path("Engine/Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.exe")
TARGETS = {"Game": ("",), "Editor": ("Editor",), "Both": ("Editor", "")}
CONFIGS = ("Development", "DebugGame", "Debug", "Shipping")
REFRESH = ("first", "added", "dependencies", "target-modules", "modules", "plugins",
           "engine-switch", "cleaned")
GUID = re.compile(r"\{[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\}", re.I)


def registered_engine(guid: str) -> Path:
    """Query the per-user registration only for the exact association in the descriptor."""
    if sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Epic Games\Unreal Engine\Builds") as key:
                value, kind = winreg.QueryValueEx(key, guid)
                if kind == winreg.REG_SZ and Path(value).is_absolute():
                    return Path(value)
        except FileNotFoundError:
            pass
    raise ValueError(f"{guid} 未注册，确认引擎目录后提供 --guid-engine")


def is_native(project: Path) -> bool:
    folder = project.parent
    if any(folder.glob("*.Target.cs")):
        return True
    for source in [folder / "Source", *(folder / "Plugins").glob("*/Source")]:
        if source.is_dir() and any(p.is_file() and p.name.endswith((".h", ".cpp", ".Build.cs", ".Target.cs"))
                                   for p in source.rglob("*")):
            return True
    return False


@dataclass(frozen=True)
class BuildPlan:
    project: Path
    target: str
    change: str
    config: str = "Development"
    engines: Path = ENGINES
    guid_engine: Path | None = None
    log: Path | None = None

    def commands(self) -> list[list[str]]:
        """Return ordered argument vectors for conventional installed Win64 targets."""
        if self.target not in TARGETS or self.config not in CONFIGS or self.change not in (*REFRESH, "body"):
            raise ValueError("未知目标、配置或改动类型")
        p = self.project.resolve()
        if not p.is_file() or p.suffix.lower() != ".uproject":
            raise ValueError(f"请指定单个 .uproject 文件，收到 {p}")
        data = json.loads(p.read_text("utf-8-sig"))
        assoc = data.get("EngineAssociation") if isinstance(data, dict) else None
        if not isinstance(assoc, str):
            raise ValueError("缺少 EngineAssociation 或格式错误")
        if GUID.fullmatch(assoc):
            engine = self.guid_engine or registered_engine(assoc)
        elif re.fullmatch(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", assoc) and self.guid_engine is None:
            engine = self.engines / f"UE_{assoc}"
        else:
            raise ValueError("EngineAssociation 非版本号或 GUID，或传入了冲突的 --guid-engine")
        if not is_native(p):
            raise ValueError("未识别到原生源码或目标，核对项目类型")
        ubt = engine.resolve() / UBT
        if not ubt.is_file():
            raise ValueError(f"找不到 {ubt}")
        name = data.get("Name", p.stem)
        if not isinstance(name, str) or not re.fullmatch(r"[\w][\w -]*", name):
            raise ValueError("核对项目和目标名")
        opts = ["-rocket", "-progress"]
        if self.log:
            opts.append(f"-Log={self.log.resolve()}")
        argv = []
        if self.change in REFRESH or not (p.parent / "Intermediate").is_dir():
            argv.append([str(ubt), "-projectfiles", f"-project={p}", "-game", *opts])
        for suffix in TARGETS[self.target]:
            argv.append([str(ubt), name + suffix, "Win64", self.config, f"-Project={p}", *opts])
        return argv


def lint(paths: list[Path]) -> list[str]:
    """Lexical checks for selected authored files. No UHT inference or build."""
    issues, headers = [], {}
    for path in dict.fromkeys(p.resolve() for p in paths):
        if path.suffix not in (".h", ".cpp", ".cs"):
            raise ValueError(f"未支持的文件类型 {path}")
        parts = [x.lower() for x in path.parts]
        if ("intermediate", "unrealsharp") in zip(parts, parts[1:]):
            issues.append(f"{path}: UnrealSharp 生成文件不应手改")
            continue
        try:
            text = path.read_bytes().decode("utf-8")
        except UnicodeError:
            issues.append(f"{path}: 非 UTF-8")
            continue
        if text.startswith("\ufeff") or "\r" in text:
            issues.append(f"{path}: 使用 UTF-8 无 BOM、LF")
        if path.suffix == ".cs" and not path.name.endswith(".Build.cs"):
            continue
        includes = []
        for i, line in enumerate(text.splitlines(), 1):
            if re.match(r"^\t* +\S", line) and not line.lstrip().startswith(("* ", "*/")):
                issues.append(f"{path}:{i}: 空格缩进")
            if path.suffix == ".cpp" and re.match(r"^\s*#\s*pragma\s+(?:end)?region\b", line):
                issues.append(f"{path}:{i}: 实现文件不使用 region")
            if path.suffix == ".h":
                include = re.match(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]', line)
                if include:
                    includes.append((i, include[1]))
        if path.suffix == ".h":
            key = path.name.casefold()
            if key in headers:
                issues.append(f"{path}: 头文件重名 {headers[key]}")
            headers[key] = path
            for i, name in includes:
                if name.endswith(".generated.h") and (
                    (i, name) != includes[-1] or name != path.stem + ".generated.h"
                ):
                    issues.append(f"{path}:{i}: {path.stem}.generated.h 须同名且为最后一个 include")
    return issues


def compare_pie(before: Path, first: Path, repeat: Path) -> tuple[int, int]:
    """Compare the two deltas of three plain-text cumulative log snapshots."""
    prev = before.read_text("utf-8-sig").splitlines()
    summaries, counts = [], []
    for path in (first, repeat):
        current = path.read_text("utf-8-sig").splitlines()
        if current[:len(prev)] != prev:
            raise ValueError("累积日志被截断、轮换或过滤条件不一致")
        delta = current[len(prev):]
        prev = current
        reports = [line[line.index("[复现性摘要]"):] for line in delta if "[复现性摘要]" in line]
        if len(reports) != 1 or not reports[0].removeprefix("[复现性摘要]").strip():
            raise ValueError("每轮需有一条非空复现性摘要")
        if any("[FAIL]" in line for line in delta):
            raise ValueError("本轮含 [FAIL]")
        summaries.append(reports[0])
        counts.append(sum("[PASS]" in line for line in delta))
    if summaries[0] != summaries[1]:
        raise ValueError("复现性摘要不一致")
    return counts[0], counts[1]


def sections(path: Path):
    """Yield heading line and section boundaries, skipping fenced sample code."""
    heading, start, fence = "", 1, ""
    lines = path.read_text("utf-8-sig").splitlines()
    for i, line in enumerate(lines, 1):
        if fence:
            if line.strip().startswith(fence):
                fence = ""
        elif line.startswith(("```", "~~~")):
            fence = line[:3]
        elif line.startswith(("# ", "## ", "### ")):
            if heading:
                yield start, i - 1, heading, lines[start - 1:i - 1]
            heading, start = line, i
    if heading:
        yield start, len(lines), heading, lines[start - 1:]


def find(query: str, folder: Path = SKILLS) -> list[str]:
    """List ranges instead of loading entire handbooks into the conversation."""
    if not query.strip():
        raise ValueError("请给出 API 全名或主题")
    hits = []
    for path in sorted(folder.glob("*/references/*.md")):
        for start, end, heading, lines in sections(path):
            if any(query.casefold() in line.casefold() for line in lines):
                hits.append(f"{path.relative_to(folder.parent).as_posix()}:{start}-{end} {heading}")
    return hits


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    plan = actions.add_parser("plan", help="仅输出 UBT 参数数组，不启动进程")
    plan.add_argument("project", type=Path)
    plan.add_argument("--target", required=True, choices=TARGETS)
    plan.add_argument("--config", default="Development", choices=CONFIGS)
    plan.add_argument("--change", required=True, choices=(*REFRESH, "body"),
                      help="body 仅用于已生成工程且没有结构变化的源码编辑")
    plan.add_argument("--engines", type=Path, default=ENGINES, help="已确认的版本安装根")
    plan.add_argument("--guid-engine", type=Path, help="仅限 GUID，用户确认的引擎目录")
    plan.add_argument("--log", type=Path, help="已确认的可写日志路径")
    actions.add_parser("lint", help="选择手写源文件").add_argument("paths", nargs="+", type=Path)
    actions.add_parser("find", help="查阅含关键字的资料行段").add_argument("query")
    actions.add_parser("pie", help="比较执行前、第一轮、第二轮的累积文本日志").add_argument(
        "logs", type=Path, nargs=3)
    args = vars(parser.parse_args())
    action = args.pop("action")
    try:
        if action == "plan":
            print(json.dumps(BuildPlan(**args).commands(), ensure_ascii=False, indent=2))
        elif action == "lint":
            errors = lint(args["paths"])
            for message in errors:
                print(message, file=sys.stderr)
            return int(bool(errors))
        elif action == "pie":
            counts = compare_pie(*args["logs"])
            print(f"摘要相同。两轮 PASS 行数 {counts}，仍需核对覆盖范围。")
        else:
            for hit in find(args["query"]):
                print(hit)
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
