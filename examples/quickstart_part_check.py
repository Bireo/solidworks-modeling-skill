"""
Minimal environment & Gate-1 verification example using sw_kit.py.
Run after installing the solidworks-modeling skill to confirm your
SolidWorks COM bridge, GB templates, and BOM libraries are ready.
"""

import os
import sys

for _candidate in (
    os.path.expanduser(r"~\.gemini\config\skills\solidworks-modeling\scripts"),
    os.path.expanduser(r"~\.claude\skills\solidworks-modeling\scripts"),
    os.path.expanduser(r"~\.codex\skills\solidworks-modeling\scripts"),
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "skills", "solidworks-modeling", "scripts")),
):
    if os.path.isdir(_candidate):
        sys.path.insert(0, _candidate)
        break

import sw_kit as swk


def main():
    env = swk.probe_environment()
    print("=== SolidWorks Modeling Skill · Environment Probe ===")
    print("SolidWorks Revision :", env["revision"])
    print("Templates Found     :", len(env["templates"]))
    for t in env["templates"]:
        print("  -", t)
    print("Material Databases  :", len(env["material_dbs"]))
    print("BOM Templates Found :", len(env["bom_templates"]))
    print("Default Archive Dir :", swk.DEFAULT_ARCHIVE_DIR)
    print("Status              : READY")


if __name__ == "__main__":
    main()
