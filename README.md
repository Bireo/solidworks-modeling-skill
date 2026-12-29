<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-banner.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/hero-banner-light.svg" />
  <img src="./assets/hero-banner.svg" alt="solidworks-modeling skill banner" width="100%" />
</picture>

<p>
  <a href="./README.md"><img src="https://img.shields.io/badge/English-0284C7?style=flat-square" alt="English" /></a>
  <a href="./README_zh.md"><img src="https://img.shields.io/badge/%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-475569?style=flat-square" alt="简体中文" /></a>
</p>

<p>
  <a href="https://github.com/Bireo/solidworks-modeling-skill/releases"><img src="https://img.shields.io/github/v/release/Bireo/solidworks-modeling-skill?style=flat-square&label=Release&color=0284C7" alt="Latest Release" /></a>
  <a href="https://github.com/Bireo/solidworks-modeling-skill/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/Bireo/solidworks-modeling-skill/ci.yml?branch=main&style=flat-square&label=CI" alt="CI Status" /></a>
  <img src="https://img.shields.io/badge/SolidWorks-2020--2026_COM-0369A1?style=flat-square" alt="SolidWorks 2020-2026 COM" />
  <img src="https://img.shields.io/badge/GB%2FT-4458_%C2%B7_10609.2-059669?style=flat-square" alt="GB/T 4458 and 10609.2" />
  <img src="https://img.shields.io/badge/Gates-6_Mandatory-4F46E5?style=flat-square" alt="6 Mandatory Gates" />
  <img src="https://img.shields.io/badge/Python-3.10%2B-D97706?style=flat-square" alt="Python 3.10+" />
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-475569?style=flat-square" alt="MIT License" /></a>
</p>

<p>
  Agent skill and deterministic <code>pywin32</code> COM toolkit (<code>sw_kit.py</code>) for SolidWorks 2020–2026.<br />
  Enforces 100% fully defined sketches, <code>IDragOperator</code> limit-mate verification, GB/T 4458 &amp; 10609.2 A3 drawings, and portable archives.
</p>

<p>
  <a href="#install">Install</a> ·
  <a href="#6-mandatory-gates">6 Mandatory Gates</a> ·
  <a href="#raw-llm-vs-solidworks-modeling">Comparison</a> ·
  <a href="#sw_kitpy-reference">sw_kit.py</a> ·
  <a href="#12-com-pitfalls-solved">12 COM Pitfalls</a> ·
  <a href="#repository-structure">Structure</a> ·
  <a href="#requirements">Requirements</a>
</p>

</div>

---

## Install

Every install method copies the full skill directory (`SKILL.md`, `scripts/sw_kit.py`, and `references/pitfalls.md`).

### 1. Agent Prompt (Antigravity, Claude Code, Codex, Cursor)

Paste this prompt into your coding agent:

```text
Install the complete solidworks-modeling skill from https://github.com/Bireo/solidworks-modeling-skill globally by running its install.ps1 (or install.py) installer, then verify sw_kit.probe_environment().
```

### 2. PowerShell One-Liner (Windows)

```powershell
# Install globally for Antigravity (~/.gemini/config/skills/solidworks-modeling) and check pywin32 + COM
irm https://raw.githubusercontent.com/Bireo/solidworks-modeling-skill/main/install.ps1 | iex
```

Install into all supported agent directories (`Antigravity`, `Claude Code`, `Codex`, `Cursor`) at once:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/Bireo/solidworks-modeling-skill/main/install.ps1))) -Target all
```

### 3. Agent Skills CLI or Python Offline Installer

```bash
# Agent Skills CLI
npx skills add Bireo/solidworks-modeling-skill

# Local clone or extracted release archive
python install.py --target all --probe
```

After installation, run [`examples/quickstart_part_check.py`](./examples/quickstart_part_check.py) to confirm SolidWorks COM attachment, GB templates, material databases, and BOM templates:

```powershell
python examples/quickstart_part_check.py
```

---

## 6 Mandatory Gates

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/pipeline-gates.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/pipeline-gates-light.svg" />
  <img src="./assets/pipeline-gates.svg" alt="6-Gate SolidWorks Pipeline" width="100%" />
</picture>

Each stage blocks progression until its automated check passes:

| Gate | Stage | Verification Contract | Enforcer |
| :--- | :--- | :--- | :--- |
| **Gate 0** | Pre-Modeling | Decompose drawings/specs, probe local templates, and run a branched `ask_question` alignment interview (scope, optional features, title block, archive format, save path) before creating any file. | `SKILL.md` Phase 0 + `probe_environment()` |
| **Gate 1** | Part Modeling | Every sketch satisfies `ConstrainedStatus == 3` (fully defined black lines, zero `(-)` markers), every feature returns `GetErrorCode2 == 0`, and bounding box, hole coordinates, diameters, and volume stay within `0.01 mm`. | `sw_kit.check_part_health()` |
| **Gate 2** | Full Pipeline | Modeling hygiene: origin-centered rectangles, construction patterns, `sgSAMELENGTH` equal constraints, edge-based vertical datums, shared `.SLDPRT` files for identical parts, localized Chinese mate names (`限制距离1`), pure-number GB dimensions. | `SKILL.md` + `sw_kit.py` |
| **Gate 3** | Physical Assembly | Zero mate errors/warnings, zero solid interferences, and real solver drag verification via `IDragOperator` (`1 mm` steps) proving both limit stops block over-travel (`blocked == True`) with `0.00 mm` off-axis drift. | `check_mate_errors()` + `check_interferences()` + `drag_component_steps()` |
| **Gate 4** | GB Engineering Drawing | **GB/T 4458** (A3 landscape, first-angle projection, locked `1:1` scale, hidden lines, centerlines, non-crossing balloons) and **GB/T 10609.2** (bottom-up BOM flush atop title block, GB material grades), followed by PNG export and visual inspection. | `setup_gb_bom()` + `add_balloon_at_point()` + PNG audit |
| **Gate 5** | Portable Packaging | Ask for archive format and save path (defaults to and auto-creates `D:\装配` if unspecified), close all docs so `~$` lock count is `0`, zip clean CAD files only, extract to an isolated temp folder, and assert `GetDependencies2` resolves 100% locally (`err == 0`). | `resolve_output_dir()` + `pack_and_verify_portability()` |

> [!TIP]
> **Why smaller LLMs stay consistent on this workflow:** `SKILL.md` is written as a strict, numbered English procedure, while all fragile COM dispatch, matrix transformation, and verification math lives in `sw_kit.py`. Models call tested Python functions instead of guessing late-bound `pywin32` calls from memory.

---

## Raw LLM vs solidworks-modeling

| Dimension | Raw LLM COM Scripting | `solidworks-modeling` |
| :--- | :--- | :--- |
| **Sketch Definition** | Blue under-defined entities (`ConstrainedStatus == 2`), hardcoded coordinates, silent `sgEQUAL` failures | `ConstrainedStatus == 3` enforced per sketch, construction symmetry, verified `sgSAMELENGTH`, edge-based heights |
| **Planar Face Sketches** | Holes cut on flipped or swapped axes on non-default faces | Deterministic `m2s_pt()` / `m2s_vec()` 16-double `ModelToSketchTransform` row-vector mapping |
| **Motion & Limit Mates** | Static fixed parts or untested `LimitDistance1` mates that pass through stops on drag | True 1-DOF mates localized to `限制距离1`, tested with `IDragOperator` `1 mm` steps and `0` interference |
| **2D Drawing Layout** | Views auto-shrunk to `1:2`, missed edges on rotated components, crossing `AutoBalloon` leaders, English material names | Locked `1:1` first-angle views, chained `asm_xform -> view_xform` edge picking, zero-cross balloons, bottom-up GB BOM (`Q235` / `45 钢` / `6061 铝合金`), PNG visual check |
| **Archive Portability** | Leftover `~$` lock files, stray `.py` scripts, broken external links on another machine | Lock-free flat archive + cross-folder extraction check via `GetDependencies2` |
| **COM Stability** | Crashes on `pywin32` 0-arg `CDispatch`, `VARIANT` null args, or modal dimension input popups | All 12 known SolidWorks COM failure modes handled inside `sw_kit.py` |

---

## sw_kit.py Reference

[`skills/solidworks-modeling/scripts/sw_kit.py`](./skills/solidworks-modeling/scripts/sw_kit.py) groups 35 core helpers across five modules: COM Bridge, Sketch & Gate 1, Assembly & Gate 3, GB Drawing & Gate 4, and Packaging & Gate 5.

<details>
<summary>View full function reference table by module</summary>

| Module | Functions | Purpose |
| :--- | :--- | :--- |
| **COM Bridge** | `get_sw()`, `cv()`, `vt_nothing()`, `sw_array()`, `probe_environment()`, `disable_dim_popup()`, `restore_dim_popup()` | Handles `pywin32` 0-arg `CDispatch` quirks, `VT_DISPATCH` null arguments, modal dimension popups, and template discovery |
| **Sketch & Gate 1** | `m2s_pt()`, `m2s_vec()`, `hv_constraint()`, `select_origin()`, `select_face_by_normal_and_coord()`, `select_bottom_edge_of_face()`, `set_circles_equal()`, `set_material_and_props()`, `check_part_health()`, `save_part_iso()` | Enforces fully defined sketches (`ConstrainedStatus == 3`), accurate face-local coordinates, `sgSAMELENGTH`, and part geometry checks |
| **Assembly & Gate 3** | `set_transform()`, `find_planar_face()`, `find_cyl_face()`, `add_mate()`, `localize_limit_mate_names()`, `check_mate_errors()`, `check_interferences()`, `drag_component_steps()` | Deterministic face lookup, `AddMate5` `status == 1` checks, interference detection, and incremental `IDragOperator` stroke testing |
| **GB Drawing & Gate 4** | `get_asm_xforms()`, `m2v_pt()`, `get_view_edges_in_sheet()`, `pick_line_edge()`, `pick_circle_edge()`, `add_drw_dim()`, `setup_gb_bom()`, `add_balloon_at_point()` | Chained model-to-sheet coordinate projection, bottom-up GB/T 10609.2 BOM tables, and non-crossing GB/T 4458.2 balloons |
| **Packaging & Gate 5** | `resolve_output_dir()`, `pack_and_verify_portability()` | Resolves target path (default `D:\装配`), verifies zero `~$` lock files, packs deliverables, and runs isolated cross-folder link verification |

</details>

---

## 12 COM Pitfalls Solved

All 12 failure modes are documented with reproducers and API notes in [`skills/solidworks-modeling/references/pitfalls.md`](./skills/solidworks-modeling/references/pitfalls.md) and guarded in `sw_kit.py`.

<details>
<summary>Expand all 12 SolidWorks COM pitfalls</summary>

1. **0-arg COM Dispatch Crash**: `pywin32` late binding inconsistently returns properties vs callable `CDispatch` objects — invoke through `cv(obj, attr)`.
2. **Blocking Dimension Popup**: Disable `swInputDimValOnCreate` (`toggle = 10`) inside a `try/finally` block so modal input boxes do not hang automation.
3. **Silent `sgEQUAL` Failure**: SolidWorks API requires `"sgSAMELENGTH"` rather than `"sgEQUAL"` for equal circle/line relations.
4. **Face-Sketch Center Rectangle Drift**: Constrain the center sketch point `sgCOINCIDENT` to `"Point1@原点"` when sketching on planar faces.
5. **Rotated Face Coordinate Frames**: Do not guess sketch axes on model faces; transform via `ModelToSketchTransform` (`m2s_pt()` / `m2s_vec()`).
6. **Diagonal Height `Status == 5` Crash**: Dimension vertical heights from the horizontal bottom model edge, never point-to-origin.
7. **Inverted Mate Success Code**: `AddMate5` returns `1` for `swAddMateError_NoError` (`0` indicates an unknown error).
8. **`Select4` Arity Mismatch**: `IEntity.Select4` expects 2 arguments; `IComponent2.Select4` expects 3 arguments.
9. **Limit Mate Bypass**: Only incremental `IDragOperator` (`DragMode=2`, `UseAbsoluteTransform=False`) exercises real solver limit stops.
10. **Auto-Scaled Drawing Views**: Re-apply `sh.SetScale(1, 1)` and `UseSheetScale = True` *after* inserting all views.
11. **`None` Drawing Component Transforms**: Read actual `Transform2` from `asm.GetComponents(False)` instead of `view.GetVisibleComponents()`.
12. **Cylindrical Shaft Balloons**: Pick `SILHOUETTE` (type `3`) at an exposed sheet coordinate so leader lines stay short and non-crossing.

</details>

---

## Repository Structure

```text
solidworks-modeling-skill/
├── README.md                                 # English documentation
├── README_zh.md                              # Chinese documentation (简体中文)
├── LICENSE                                   # MIT License
├── CONTRIBUTING.md                           # Contribution & verification guidelines
├── SECURITY.md                               # Security & local COM execution policy
├── CODE_OF_CONDUCT.md                        # Contributor Covenant v2.1
├── install.ps1                               # Windows PowerShell installer
├── install.py                                # Cross-agent Python installer & probe
├── .github/
│   ├── workflows/ci.yml                      # Syntax, structure, SVG, and link checks
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── ISSUE_TEMPLATE/
├── assets/
│   ├── hero-banner.svg                       # Hero banner (dark theme)
│   ├── hero-banner-light.svg                 # Hero banner (light theme)
│   ├── pipeline-gates.svg                    # 6-Gate diagram (dark theme)
│   └── pipeline-gates-light.svg              # 6-Gate diagram (light theme)
├── examples/
│   └── quickstart_part_check.py              # Post-install environment probe script
└── skills/
    └── solidworks-modeling/                  # Agent Skills discovery directory
        ├── SKILL.md                          # Directive English 6-Gate SOP
        ├── scripts/
        │   └── sw_kit.py                     # SolidWorks COM helper library
        └── references/
            └── pitfalls.md                   # 12 COM pitfalls & GB drafting reference
```

---

## Requirements

- **OS**: Windows 10 / 11
- **CAD**: SOLIDWORKS 2020–2026 (tested on SOLIDWORKS 2026 / Rev 34.0.0 with GB templates)
- **Python**: Python 3.10+ with `pywin32` (checked and installed automatically by `install.ps1` / `install.py`)

---

## Star History

<div align="center">
  <a href="https://www.star-history.com/#Bireo/solidworks-modeling-skill&Date">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=Bireo/solidworks-modeling-skill&type=Date&theme=dark" />
      <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=Bireo/solidworks-modeling-skill&type=Date" />
      <img alt="Star History Chart" src="https://api.star-history.com/svg?repos=Bireo/solidworks-modeling-skill&type=Date" width="100%" />
    </picture>
  </a>
</div>

---

More from Bireo: [github.com/Bireo](https://github.com/Bireo) · [Contributing](./CONTRIBUTING.md) · [Security](./SECURITY.md) · [MIT License](./LICENSE)
