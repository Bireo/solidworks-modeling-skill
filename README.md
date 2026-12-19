<div align="center">

<img src="./assets/hero-banner.svg" alt="solidworks-modeling skill banner" width="100%" />

<p>
  <a href="./README.md"><strong>English</strong></a> ·
  <a href="./README_zh.md"><strong>简体中文</strong></a>
</p>

<p>
  <img src="https://img.shields.io/badge/SolidWorks-2020--2026_COM-0284C7?style=flat-square&logo=dassaultsystemes&logoColor=white" alt="SolidWorks COM" />
  <img src="https://img.shields.io/badge/Standards-GB%2FT_4458_%C2%B7_10609.2-10B981?style=flat-square" alt="GB Standards" />
  <img src="https://img.shields.io/badge/Quality_Gates-6_Mandatory-6366F1?style=flat-square" alt="6 Mandatory Gates" />
  <img src="https://img.shields.io/badge/Python-3.10%2B_%C2%B7_pywin32-F59E0B?style=flat-square&logo=python&logoColor=white" alt="Python pywin32" />
  <img src="https://img.shields.io/badge/License-MIT-64748B?style=flat-square" alt="MIT License" />
</p>

**Production-grade Agent Skill & deterministic Python COM toolkit (`sw_kit.py`) that enables even lightweight AI models to deliver 100%-fully-defined SolidWorks parts, physically verified assemblies, GB/T 4458 engineering drawings, and portable archives indistinguishable from senior mechanical engineer work.**

</div>

---

## One-Click Complete Installation

Choose whichever installation path fits your workflow—every method installs the **full package** (`SKILL.md` + `scripts/sw_kit.py` + `references/pitfalls.md`):

### Option A · AI Agent One-Sentence Prompt Install (Recommended)

Paste this single instruction into **Antigravity, Claude Code, Codex, or Cursor**:

```text
Install the complete solidworks-modeling skill from https://github.com/Bireo/solidworks-modeling-skill globally by running its install.ps1 (or install.py) installer, then verify sw_kit.probe_environment().
```

> Chinese prompt equivalent:
> `请从 https://github.com/Bireo/solidworks-modeling-skill 一键安装完整版 solidworks-modeling skill 到全局目录，并运行环境自检。`

### Option B · PowerShell One-Liner (Windows)

```powershell
# Install globally for Antigravity (~/.gemini/config/skills/solidworks-modeling) + auto-check pywin32 & COM
irm https://raw.githubusercontent.com/Bireo/solidworks-modeling-skill/main/install.ps1 | iex
```

Install into **all** agent clients (`Antigravity` + `Claude Code` + `Codex` + `Cursor`) at once:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/Bireo/solidworks-modeling-skill/main/install.ps1))) -Target all
```

### Option C · Agent Skills CLI / Python Offline Installer

```bash
# Agent Skills ecosystem CLI
npx skills add Bireo/solidworks-modeling-skill

# Or run directly from a downloaded release zip / local clone
python install.py --target all --probe
```

---

## Architecture: 6 Mandatory Non-Skippable Gates

<img src="./assets/pipeline-gates.svg" alt="6-Gate SolidWorks Pipeline" width="100%" />

Weak or mid-tier LLMs fail at CAD automation because they skip verification, hardcode brittle coordinates, ignore SolidWorks COM quirks, and produce blue under-defined sketches. This skill eliminates variance by enforcing **six hard stop-gates**:

| Gate | Stage | Hard Verification Contract | Automated Enforcer |
| :--- | :--- | :--- | :--- |
| **Gate 0** | Pre-Modeling | Fully understand drawings/specs, probe templates, then run an **interactive alignment interview** (`ask_question`, one branch at a time) to lock scope, optional features, title-block fields, archive format, and save path before creating a single file. | `SKILL.md` Phase 0 + `probe_environment()` |
| **Gate 1** | Part Modeling | Every sketch MUST satisfy `ConstrainedStatus == 3` (100% black fully defined, zero `(-)` markers), every feature `GetErrorCode2 == 0`, and bounding box / hole coordinates / diameters / volume within `0.01 mm`. | `sw_kit.check_part_health()` |
| **Gate 2** | Full Pipeline | **Anti-AI Desensitization**: origin-centered rectangles, construction patterns, `sgSAMELENGTH` equal constraints, edge-based vertical dimensions, shared `.SLDPRT` for repeat components, localized Chinese mate names (`限制距离1`), pure-number GB dimensions. | `SKILL.md` + `sw_kit.py` |
| **Gate 3** | Physical Assembly | Zero mate errors/warnings, zero solid interferences, and **real solver drag proof** via `IDragOperator` (`1 mm` steps) confirming both limit stops block over-travel (`blocked == True`) and non-DOF axes have `0.00 mm` drift. | `check_mate_errors()` + `check_interferences()` + `drag_component_steps()` |
| **Gate 4** | GB Engineering Drawing | **GB/T 4458** (A3 landscape, first-angle projection, true `1:1` scale, hidden lines, centerlines, non-crossing balloons) + **GB/T 10609.2** (bottom-up BOM flush atop title block, GB material grades). **Export PNG and visually audit every pixel.** | `setup_gb_bom()` + `add_balloon_at_point()` + `read_file` PNG check |
| **Gate 5** | Portable Packaging | **Mandatory dual prompt**: ask user for archive format AND save path (**auto-creates and defaults to `D:\装配`** if unspecified). Flush all `~$` lock files, zip only clean CAD deliverables, extract to isolated temp folder, and assert `GetDependencies2` resolves 100% locally (`err == 0`). | `resolve_output_dir()` + `pack_and_verify_portability()` |

---

## Why This Skill Outperforms Raw LLM Prompting

| Failure Dimension | Typical Raw LLM Output | `solidworks-modeling` Skill |
| :--- | :--- | :--- |
| **Sketch Definition** | Blue under-defined lines (`ConstrainedStatus == 2`), dead hardcoded coords, broken `sgEQUAL` calls | **100% black (`Status == 3`)**, construction rectangles/centerlines, verified `sgSAMELENGTH`, edge-based datums |
| **Face Sketch Orientation** | Holes cut on swapped axes when sketching on non-default planar faces | Deterministic `m2s_pt()` / `m2s_vec()` 16-double `ModelToSketchTransform` row-vector mapping |
| **Motion & Limit Mates** | Static fixed parts or untested limit mates named `LimitDistance1` that fail on drag | True 1-DOF mates localized to `限制距离1`, proven via `IDragOperator` 1 mm step over-travel blocking + 0 interference |
| **2D Drawing Layout** | Auto-shrunk `1:2` views, missed rotated-part edges, `AutoBalloon` leaders slicing across dimensions, English library material names | Locked `1:1` first-angle views, chained `asm_xform -> view_xform` edge picking, zero-cross balloons, bottom-up GB BOM showing `Q235 / 45 钢 / 6061 铝合金`, visual PNG self-check |
| **Delivery Portability** | Leftover `~$` lock files, stray `.py` scripts, broken external file links on reviewer's PC | Lock-free flat archive + automated cross-folder extraction & `GetDependencies2` portability verification |
| **Weak-Model Reliability** | Collapses on `pywin32` COM `VARIANT` / 0-arg dispatch errors | Directive English `SKILL.md` + zero-dependency `sw_kit.py` wraps all 12 COM pitfalls out of the box |

---

## `sw_kit.py` Deterministic Toolkit Reference

Every low-level SolidWorks COM pitfall is encapsulated into clean, composable functions in [`skills/solidworks-modeling/scripts/sw_kit.py`](./skills/solidworks-modeling/scripts/sw_kit.py):

| Module | Functions | Purpose |
| :--- | :--- | :--- |
| **COM Bridge** | `get_sw()`, `cv()`, `vt_nothing()`, `sw_array()`, `probe_environment()`, `disable_dim_popup()`, `restore_dim_popup()` | Eliminates `pywin32` 0-arg `CDispatch` errors, modal dimension popups, and hardcoded template paths |
| **Sketch & Gate 1** | `m2s_pt()`, `m2s_vec()`, `hv_constraint()`, `select_origin()`, `select_face_by_normal_and_coord()`, `select_bottom_edge_of_face()`, `set_circles_equal()`, `set_material_and_props()`, `check_part_health()`, `save_part_iso()` | Guarantees 100% black fully defined human sketches (`sgSAMELENGTH`, edge-based heights, accurate face transforms) |
| **Assembly & Gate 3** | `set_transform()`, `find_planar_face()`, `find_cyl_face()`, `add_mate()`, `localize_limit_mate_names()`, `check_mate_errors()`, `check_interferences()`, `drag_component_steps()` | Deterministic face selection, `status == 1` validation, real `IDragOperator` solver limit verification |
| **GB Drawing & Gate 4** | `get_asm_xforms()`, `m2v_pt()`, `get_view_edges_in_sheet()`, `pick_line_edge()`, `pick_circle_edge()`, `add_drw_dim()`, `setup_gb_bom()`, `add_balloon_at_point()` | Chained world-to-sheet edge mapping, bottom-up GB/T 10609.2 BOM, clean zero-crossing GB/T 4458.2 balloons |
| **Packaging & Gate 5** | `resolve_output_dir()`, `pack_and_verify_portability()` | Enforces `D:\装配` default path, zero `~$` lock files, and isolated cross-folder reference verification |

---

## 12 SolidWorks COM Pitfalls Solved Out of the Box

Full technical details live in [`skills/solidworks-modeling/references/pitfalls.md`](./skills/solidworks-modeling/references/pitfalls.md). Highlights:

1. **0-arg COM Dispatch Crash**: `pywin32` late-binding returns properties or callable `CDispatch` objects -> always invoke via `cv(obj, attr)`.
2. **Blocking Dimension Popup**: Disable `swInputDimValOnCreate` (`toggle = 10`) in a `try/finally` block.
3. **Silent `sgEQUAL` Failure**: SolidWorks API requires **`"sgSAMELENGTH"`** for equal circle/line constraints.
4. **Face-Sketch Center Rectangle Drift**: Constrain the center sketch point `sgCOINCIDENT` to `"Point1@原点"` on planar faces.
5. **Rotated Face Coordinate Frames**: Never guess sketch axes on model faces; transform via `ModelToSketchTransform`.
6. **Diagonal Height `Status == 5` Crash**: Dimension height from the horizontal bottom model edge, never point-to-Origin.
7. **Inverted Mate Success Code**: `AddMate5` returns `1` for `swAddMateError_NoError` (`0` = unknown error).
8. **`Select4` Arity Mismatch**: `IEntity.Select4` takes 2 args; `IComponent2.Select4` takes 3 args.
9. **Limit Mate Bypass**: Only incremental `IDragOperator` (`DragMode=2`, `UseAbsoluteTransform=False`) tests true solver stops.
10. **Auto-Scaled Drawing Views**: Re-apply `sh.SetScale(1, 1)` + `UseSheetScale = True` *after* creating all views.
11. **`None` Drawing Component Transforms**: Pull real `Transform2` from `asm.GetComponents(False)`, not `view.GetVisibleComponents()`.
12. **Cylindrical Shaft Balloons**: Pick `SILHOUETTE` (type `3`) at an exposed sheet coordinate so leaders stay short and non-crossing.

---

## Repository Structure

```text
solidworks-modeling-skill/
├── README.md                          # English documentation (this file)
├── README_zh.md                       # Chinese documentation (简体中文)
├── LICENSE                            # MIT License
├── install.ps1                        # Windows PowerShell 1-line complete installer
├── install.py                         # Cross-agent Python complete installer & verifier
├── assets/
│   ├── hero-banner.svg                # Engineering blueprint hero banner
│   └── pipeline-gates.svg             # 6-Gate pipeline diagram
├── examples/
│   └── quickstart_part_check.py       # Minimal post-install environment probe script
└── skills/
    └── solidworks-modeling/           # Standard Agent Skills discovery directory
        ├── SKILL.md                   # Directive English 6-Gate SOP
        ├── scripts/
        │   └── sw_kit.py              # Production-tested SolidWorks COM toolkit
        └── references/
            └── pitfalls.md            # 12 COM pitfalls + GB/T drafting & anti-AI checklist
```

## Requirements

- **OS**: Windows 10 / 11
- **CAD**: SOLIDWORKS 2020–2026 (tested on SOLIDWORKS 2026 / Rev 34.0.0 with GB templates)
- **Runtime**: Python 3.10+ with `pywin32` (auto-installed by `install.ps1` / `install.py`)
