#!/usr/bin/env python3
"""Release gate for the Nexus upload: says what is still missing. Exit 0 = ready, 1 = not ready.

The checks are pure functions over plain values (tested in tools/tests/test_release_check.py);
main() only gathers the facts from the repo, git, the zip and ffprobe.
    tools/release_check.py
"""
import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import NamedTuple, Optional

UNTESTED_MARKER = "Not played in the headset yet"
STILL_SIZE = (1920, 1080)
HEADER_SIZE = (1300, 372)
HEADER_MAX_BYTES = 400_000
EXTENSIONS = {"still": ".jpg", "header": ".jpg", "gif": ".gif", "video": ".mp4"}
ZIP_DLL = "SlamDisarm/SlamDisarm.dll"
ZIP_MANIFEST = "SlamDisarm/manifest.json"


class MediaFacts(NamedTuple):
    width: int
    height: int
    size: int


def manifest_version(text: str) -> Optional[str]:
    return json.loads(text).get("ModVersion")


def changelog_top_version(text: str) -> Optional[str]:
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return None


def check_versions(manifest: Optional[str], changelog: Optional[str]) -> list:
    if changelog is None:
        return ["changelog.txt has no version"]
    if manifest != changelog:
        return [f"manifest says {manifest}, changelog.txt starts with {changelog}"]
    return []


def option_names(cs_text: str) -> list:
    return re.findall(r'ModOption\("([^"]+)"', cs_text)


def check_options(names: list, readme: str, description: str) -> list:
    if not names:
        return ["no Mod Menu options found in ModOptions.cs"]
    problems = []
    for label, text in (("README.md", readme), ("description.bbcode", description)):
        missing = [n for n in names if n not in text]
        if missing:
            problems.append(f"{label} lacks option(s): {', '.join(missing)}")
    return problems


def check_untested_marker(description: str) -> list:
    if UNTESTED_MARKER in description:
        return [f'description.bbcode still says "{UNTESTED_MARKER}" (remove after the headset check)']
    return []


def cut_list_outputs(tsv: str) -> list:
    outputs = []
    for line in tsv.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        fields = line.split("\t")
        kind, name = fields[0], fields[4] if len(fields) > 4 else None
        ext = EXTENSIONS.get(kind)
        outputs.append((kind, name + ext if ext and name else None))
    return outputs


def check_cut_list(outputs: list) -> list:
    problems = [f"cuts.tsv: unknown kind or missing name in a {kind} line" for kind, name in outputs if name is None]
    names = {name for _, name in outputs}
    if "01-thumb.jpg" not in names:
        problems.append("cuts.tsv has no 01-thumb still (the Nexus thumbnail)")
    if not any(kind == "header" for kind, _ in outputs):
        problems.append("cuts.tsv has no header line")
    return problems


def check_media(kind: str, name: str, facts: Optional[MediaFacts]) -> list:
    if name.startswith("draft-"):
        return [f"{name} is a draft from the harness film"]
    if facts is None:
        return [f"release/media/{name} missing (tools/nexus-media.sh batch release/nexus/cuts.tsv)"]
    size = (facts.width, facts.height)
    problems = []
    want = HEADER_SIZE if kind == "header" else STILL_SIZE if kind in ("still", "video") else None
    if want and size != want:
        problems.append(f"{name} is {size[0]}x{size[1]}, wants {want[0]}x{want[1]}")
    if kind == "header" and facts.size > HEADER_MAX_BYTES:
        problems.append(f"{name} is {facts.size} bytes, Nexus' header cap is {HEADER_MAX_BYTES}")
    return problems


def check_zip(entries: Optional[dict], dll_md5: str) -> list:
    if entries is None:
        return ["release zip missing (tools/package.sh)"]
    problems = [f"zip lacks {path}" for path in (ZIP_DLL, ZIP_MANIFEST) if path not in entries]
    if ZIP_DLL in entries and entries[ZIP_DLL] != dll_md5:
        problems.append("zip holds a different SlamDisarm.dll than the current build (run tools/package.sh)")
    return problems


def check_git(status: str, ahead: Optional[int]) -> list:
    problems = []
    if status.strip():
        problems.append("uncommitted changes")
    if ahead is None:
        problems.append("cannot tell whether main is pushed (no upstream)")
    elif ahead:
        problems.append(f"{ahead} commit(s) not pushed")
    return problems


# ---- fact gathering (thin) ----

def _md5(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def _media_facts(path: Path) -> Optional[MediaFacts]:
    if not path.is_file():
        return None
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
         "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True).stdout.strip()
    width, height = (int(v) for v in out.split(",")[:2])
    return MediaFacts(width, height, path.stat().st_size)


def _zip_entries(path: Path) -> Optional[dict]:
    if not path.is_file():
        return None
    with zipfile.ZipFile(path) as z:
        return {n: _md5(z.read(n)) for n in z.namelist() if not n.endswith("/")}


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    nexus = root / "release" / "nexus"
    read = lambda p: p.read_text(encoding="utf-8")  # noqa: E731
    version = manifest_version(read(root / "src/SlamDisarm/manifest.json"))
    description = read(nexus / "description.bbcode")
    outputs = cut_list_outputs(read(nexus / "cuts.tsv"))
    ahead = _git(root, "rev-list", "--count", "@{u}..HEAD")

    sections = {
        "version": check_versions(version, changelog_top_version(read(nexus / "changelog.txt"))),
        "texts": check_options(option_names(read(root / "src/SlamDisarm/ModOptions.cs")), read(root / "README.md"),
                               description) + check_untested_marker(description),
        "cut list": check_cut_list(outputs),
        "media": [p for kind, name in outputs if name
                  for p in check_media(kind, name, _media_facts(root / "release/media" / name))],
        "zip": check_zip(_zip_entries(root / f"release/out/SlamDisarm-{version}.zip"),
                         _md5((root / "dist/SlamDisarm/SlamDisarm.dll").read_bytes())),
        "git": check_git(_git(root, "status", "--porcelain").stdout,
                         int(ahead.stdout) if ahead.returncode == 0 else None),
    }
    for section, problems in sections.items():
        print(f"{'PASS' if not problems else 'FAIL'}  {section}")
        for problem in problems:
            print(f"      - {problem}")
    ready = not any(sections.values())
    print(f"\nSlam Disarm {version}: {'ready for Nexus' if ready else 'not ready'}")
    return 0 if ready else 1


if __name__ == "__main__":
    sys.exit(main())
