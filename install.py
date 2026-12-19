#!/usr/bin/env python3
"""
Cross-agent one-click installer for the complete solidworks-modeling skill package.

Usage:
    python install.py                       # Install globally into Antigravity (~/.gemini/config/skills)
    python install.py --target all          # Install into Antigravity, Claude Code, Codex, and Cursor
    python install.py --target workspace    # Install into ./.agents/skills/solidworks-modeling
    python install.py --probe               # Also probe local SolidWorks templates & material libraries
"""

import argparse
import io
import os
import py_compile
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

REPO = "Bireo/solidworks-modeling-skill"
BRANCH = "main"
SKILL_SUBPATH = os.path.join("skills", "solidworks-modeling")


def get_targets(home):
    return {
        "antigravity": os.path.join(home, ".gemini", "config", "skills", "solidworks-modeling"),
        "claude": os.path.join(home, ".claude", "skills", "solidworks-modeling"),
        "codex": os.path.join(home, ".codex", "skills", "solidworks-modeling"),
        "cursor": os.path.join(home, ".cursor", "skills", "solidworks-modeling"),
        "workspace": os.path.join(os.getcwd(), ".agents", "skills", "solidworks-modeling"),
    }


def resolve_source_dir():
    here = os.path.dirname(os.path.abspath(__file__))
    local = os.path.join(here, SKILL_SUBPATH)
    if os.path.isfile(os.path.join(local, "SKILL.md")):
        return local, None

    url = f"https://github.com/{REPO}/archive/refs/heads/{BRANCH}.zip"
    print(f"[1/3] Downloading complete skill archive from {url} ...")
    tmp = tempfile.mkdtemp(prefix="sw_skill_install_")
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = resp.read()
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        zf.extractall(tmp)
    top_dirs = [os.path.join(tmp, d) for d in os.listdir(tmp) if os.path.isdir(os.path.join(tmp, d))]
    if not top_dirs:
        raise RuntimeError("Downloaded archive is empty.")
    src = os.path.join(top_dirs[0], SKILL_SUBPATH)
    if not os.path.isfile(os.path.join(src, "SKILL.md")):
        raise RuntimeError(f"SKILL.md not found in {src}")
    return src, tmp


def ensure_pywin32():
    try:
        import win32com.client  # noqa: F401
        import pythoncom  # noqa: F401
        return True
    except ImportError:
        if os.name != "nt":
            return False
        print("  Installing missing dependency: pywin32 ...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", "pywin32"])
        return True


def main():
    parser = argparse.ArgumentParser(description="Install solidworks-modeling complete skill package.")
    parser.add_argument(
        "--target",
        choices=["antigravity", "claude", "codex", "cursor", "workspace", "all"],
        default="antigravity",
        help="Target agent skill directory (default: antigravity).",
    )
    parser.add_argument("--probe", action="store_true", help="Attach to SolidWorks and probe templates/materials.")
    args = parser.parse_args()

    src_dir, tmp_dir = resolve_source_dir()
    try:
        targets = get_targets(os.path.expanduser("~"))
        chosen = ["antigravity", "claude", "codex", "cursor"] if args.target == "all" else [args.target]

        print("[2/3] Installing complete skill package (SKILL.md + scripts/sw_kit.py + references/pitfalls.md)...")
        installed = []
        for name in chosen:
            dst = targets[name]
            if os.path.exists(dst):
                shutil.rmtree(dst)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copytree(src_dir, dst)
            installed.append((name, dst))
            print(f"  [OK] {name:12s} -> {dst}")

        print("[3/3] Verifying installation & sw_kit.py ...")
        kit_path = os.path.join(installed[0][1], "scripts", "sw_kit.py")
        py_compile.compile(kit_path, doraise=True)
        if os.name == "nt":
            ensure_pywin32()
            sys.path.insert(0, os.path.dirname(kit_path))
            import sw_kit
            print(f"  [OK] sw_kit.py verified. Default archive path: {sw_kit.DEFAULT_ARCHIVE_DIR}")
            if args.probe:
                env = sw_kit.probe_environment()
                print(f"  [OK] SolidWorks Rev={env['revision']}, Templates={len(env['templates'])}, BOM={len(env['bom_templates'])}")
        else:
            print("  [OK] Skill files installed (SolidWorks COM requires Windows).")

        print("\nDone! Restart or open a new AI chat session to activate `solidworks-modeling`.")
    finally:
        if tmp_dir and os.path.exists(tmp_dir):
            shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
