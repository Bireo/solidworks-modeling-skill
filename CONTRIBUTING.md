# Contributing to solidworks-modeling-skill

Contributions that improve SolidWorks COM reliability, GB/T drafting compliance, installer behavior, or documentation are welcome.

## Scope & Conventions

- Keep `skills/solidworks-modeling/SKILL.md` in concise, imperative English so smaller LLMs follow gate checks reliably.
- Keep `skills/solidworks-modeling/scripts/sw_kit.py` free of third-party dependencies beyond `pywin32` (Windows only).
- Document any newly discovered SolidWorks COM edge case in `skills/solidworks-modeling/references/pitfalls.md` with its API name, failure behavior, and fix.
- Keep `README.md` and `README_zh.md` aligned when adding features, flags, or files.

## Local Verification

Before opening a pull request, run the syntax check:

```bash
python -m py_compile install.py skills/solidworks-modeling/scripts/sw_kit.py examples/quickstart_part_check.py
```

If you changed `sw_kit.py` or `SKILL.md` COM workflows, also test on a Windows machine with SOLIDWORKS 2020–2026 running:

```powershell
python examples/quickstart_part_check.py
```

Include the SOLIDWORKS revision (for example, `34.0.0`) and which gates (Gate 0–5) you verified in your pull request description.

## Pull Request Process

1. Fork the repository and create a focused branch from `main`.
2. Make minimal, testable changes without bundling unrelated formatting edits.
3. Verify CI checks pass on your PR.
4. Fill out the pull request template clearly so reviewers can reproduce any CAD behavior.
