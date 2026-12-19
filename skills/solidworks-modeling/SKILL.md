---
name: solidworks-modeling
description: >-
  End-to-end industry-standard SolidWorks 3D part modeling, physical assembly,
  GB/T 4458 and GB/T 10609.2 engineering drawing, and portable packaging
  workflow via Python COM (pywin32). Enforces 6 mandatory non-skippable quality
  gates: (0) interactive alignment interview after fully understanding project
  requirements, (1) 100% fully defined human-style sketches (ConstrainedStatus==3),
  (2) full-pipeline anti-AI desensitization, (3) DragOperator motion-limit and
  zero-interference verification, (4) PNG visual self-check of GB drawings, and
  (5) mandatory pre-packaging user prompts for archive format and save path
  (defaulting to D:\装配). Activate whenever the user requests SolidWorks part
  modeling, assemblies, 2D engineering drawings, or CAD deliverable packaging.
---

# SolidWorks End-to-End Modeling, Assembly & GB Drawing Workflow

This skill turns SolidWorks 2026 + Python `pywin32` automation into a strict, deterministic, 6-gate engineering pipeline backed by the ready-to-use toolkit [sw_kit.py](./scripts/sw_kit.py) and the COM/GB reference guide [pitfalls.md](./references/pitfalls.md).

> **HARD RULE**: Execute `Phase 0 -> Phase 5` strictly in order. All **6 Mandatory Gates** are non-skippable regardless of model tier. Never advance to the next phase while any gate condition is failing.

---

## Mandatory Quality Gates Overview

| Gate | Trigger Point | Hard Pass Criteria (Fail = Stop & Fix) |
| :--- | :--- | :--- |
| **Gate 0** | After full requirement intake, BEFORE first part | **Interactive Alignment Interview**: Fully parse drawings/specs and probe the local SolidWorks environment, then run `ask_question` branch-by-branch (one focused decision at a time with a `(Recommended)` default) to lock down scope, optional features, title-block fields, archive format, and save path before modeling. |
| **Gate 1** | After each `.SLDPRT` | **Zero-Tolerance Fully Defined Sketches**: Call `sw_kit.check_part_health()`. Every sketch MUST have `ConstrainedStatus == 3` (all black, zero `(-)` under-defined markers), every feature `GetErrorCode2 == 0`, and bounding box / hole coordinates / diameters / volume / density within `0.01 mm` of spec. |
| **Gate 2** | Across all phases | **Full-Pipeline Anti-AI Desensitization**: Origin-centered geometry, construction rectangles/centerlines, `sgSAMELENGTH` equal-hole constraints, edge-based vertical height dimensions, clean non-overlapping external dimension labels, shared `.SLDPRT` for repeated parts, localized Chinese mate names (`"限制距离1"`), and pure-number stepped GB drawing dimensions with zero robotic parenthetical labels. |
| **Gate 3** | After `.SLDASM` | **Physical Motion & Zero-Interference Proof**: Zero mate errors (`check_mate_errors() == []`), zero solid interferences (`check_interferences() == 0`), and `drag_component_steps()` (`IDragOperator`, `1 mm` steps) proving both travel-limit stops block over-travel (`blocked == True`), non-DOF axes remain locked (`0.00 mm` drift), and the moving part is returned to its nominal/mid-stroke pose before saving. |
| **Gate 4** | After `.SLDDRW` | **GB Drawing + Visual PNG Audit**: Compliant with **GB/T 4458** (first-angle projection, 1:1 preferred, hidden lines, centerlines, non-crossing balloons) and **GB/T 10609.2** (bottom-up BOM flush above title block). MUST export a PNG preview and inspect it via `read_file`; iterate until zero visual defects remain. |
| **Gate 5** | Before final delivery | **Dual Packaging Prompt + Lock-Free Portable Verification**: MUST ask the user for BOTH (1) archive format and (2) save path (if unspecified or unanswered, automatically create and save to `D:\装配`). Close all SolidWorks docs (`~$` lock count == 0), package only clean CAD deliverables, then extract to an isolated temp folder and verify `GetDependencies2` resolves 100% of references locally with `err == 0`. |

---

## Phase 0: Environment Probe, Spec Decomposition & [Gate 0] Interactive Interview

1. **Probe the local environment first** (never hardcode paths or guess template names):
   ```python
   import os, sys
   for _p in (
       os.path.expanduser(r"~\.gemini\config\skills\solidworks-modeling\scripts"),
       os.path.expanduser(r"~\.claude\skills\solidworks-modeling\scripts"),
       os.path.expanduser(r"~\.codex\skills\solidworks-modeling\scripts"),
       os.path.abspath(r".agents\skills\solidworks-modeling\scripts"),
   ):
       if os.path.isdir(_p):
           sys.path.insert(0, _p)
           break
   import sw_kit as swk
   env = swk.probe_environment()
   ```
   Confirm SolidWorks revision, GB templates (`gb_part.prtdot`, `gb_assembly.asmdot`, `gb_a3.drwdot`), material DB (`solidworks materials.sldmat`), and BOM template (`bom-material.sldbomtbt`).
2. **Decompose the entire specification silently before asking questions**:
   - Inventory every unique part, instance count, shared-file reuse, outer dimensions, hole diameters/spacings/depths, materials, and grading rubric weights.
   - Compute exact assembly geometry, clearances, travel limits (`inner_gap - slider_length`), and expected volumes/bounding boxes.
3. **[Gate 0 — MANDATORY] Run an Interactive Alignment Interview**:
   - After fully understanding the project, **MUST** use `ask_question` to resolve every design/delivery decision one branch at a time (always placing `(Recommended)` first):
     1. **Deliverable scope**: Parts + assembly only, or also 2D GB engineering drawing (`.SLDDRW`), optional challenges (fasteners, exploded view, motion study)?
     2. **Optional features & craftsmanship**: Optional chamfers/fillets, simplified vs. Hole Wizard threads, material grade mapping.
     3. **Naming & Title Block**: File naming convention, designer name (`设计`), drawing number (`代号`), date format (`设计日期`).
     4. **Archive format & save path (MANDATORY)**: Target format (`.zip`, `.rar`, uncompressed folder, optional PDF preview) and destination path (state explicitly that if left unspecified, files default to `D:\装配`).
   - **Never start creating CAD files before Gate 0 alignment is complete.**

---

## Phase 1: 3D Part Modeling ([Gate 1] + [Gate 2])

Write modeling scripts inside a scratch/temp directory and import [sw_kit.py](./scripts/sw_kit.py). **Never leave `.py` scripts or preview images inside the user's deliverable folder.**

### Mandatory Human-Style Sketching & Anti-AI Rules

1. **Suppress blocking popups**: Always wrap execution in `old = swk.disable_dim_popup(sw)` / `finally: swk.restore_dim_popup(sw, old)`.
2. **Natural human feature tree**:
   - Build base solids on standard reference planes (`"前视基准面"`, `"上视基准面"`, `"右视基准面"`) using origin-centered rectangles (`CreateCenterRectangle`) or an origin-coincident vertical centerline with symmetric left/right edges and a bottom edge coincident with the origin (matching the drawing datum).
   - Use **Mid-Plane (`swEndCondMidPlane`)** extrusions for symmetric components so reference planes naturally bisect the part.
   - Split features cleanly like a human engineer (`Boss-Extrude -> Cut-Extrude (guide holes) -> Cut-Extrude (mounting holes) -> Chamfer`). Never cram unrelated operations into one sketch.
3. **100% Fully Defined Sketch Patterns** (see [pitfalls.md](./references/pitfalls.md) for COM pitfalls):
   - **4-hole symmetric patterns**: Draw a construction center rectangle, explicitly constrain its center point `sgCOINCIDENT` to `"Point1@原点"`, place 4 circles coincident with its 4 corners, link all 4 circles with `swk.set_circles_equal(doc, circles)` (`"sgSAMELENGTH"`, NEVER `"sgEQUAL"`), and dimension only one diameter + center-to-center spacings.
   - **2-hole symmetric patterns**: Origin-coincident construction centerline(s) + `sgSYMMETRIC` on centers + `swk.set_circles_equal()` + center distance + single diameter.
   - **Height from bottom edge**: Always select the horizontal bottom model edge via `swk.select_bottom_edge_of_face()` + circle center so `AddDimension2` produces a pure vertical distance (never point-to-origin diagonal distance).
   - **Planar face sketches**: Always map 3D coordinates and axis directions through `swk.m2s_pt(doc, x, y, z)` and `swk.m2s_vec(doc, vx, vy, vz)` before sketching or adding `sgHORIZONTAL2D`/`sgVERTICAL2D`.
   - **Clean dimension layout**: Place dimension text `8-16 mm` outside the contour with zero text collisions.
4. **Materials & GB Custom Properties**:
   - Call `swk.set_material_and_props(doc, sw_mat_name, gb_mat_label, part_name)` to assign both the physical SolidWorks library material (accurate density/appearance) and GB custom properties (`"名称"`, `"材料"`, e.g. `"Q235"`, `"45 钢"`, `"6061 铝合金"`).
5. **[Gate 1 Check]**: Run `swk.check_part_health(doc, part_name, expected_box_mm=...)` before `swk.save_part_iso()`. Abort and fix immediately if ANY sketch returns `ConstrainedStatus != 3` or any feature error is non-zero.

---

## Phase 2: Physical Assembly & Motion Verification ([Gate 2] + [Gate 3])

1. **Reuse shared part files**: Repeated components MUST be inserted from the exact same `.SLDPRT` file.
2. **Pre-pose then mate**:
   - Float the base component, set its transform to `(0, 0, 0)` with `swk.set_transform()`, then re-fix it (`FixComponent()`).
   - Pre-position every other component near its final pose with `swk.set_transform()` before mating so the solver never flips orientation.
   - Select faces deterministically in component-local coordinates via `swk.find_planar_face()` and `swk.find_cyl_face()`.
   - Add genuine physical mates with `swk.add_mate()` (checks `status == 1`, `swAddMateError_NoError`): `swMateCOINCIDENT`, `swMateCONCENTRIC` (with `lock_rot=True` for fixed shafts/rods), and `swMateDISTANCE` with `dist_min`/`dist_max` for travel limits.
   - Call `swk.localize_limit_mate_names(asm)` to rename English API mate names (e.g. `LimitDistance1` -> `"限制距离1"`).
3. **[Gate 3 Check — MANDATORY]**:
   - Assert `swk.check_mate_errors(asm) == []`.
   - Assert `swk.check_interferences(asm) == 0`.
   - For every moving component, run `swk.drag_component_steps()` (`IDragOperator`, `DragMode=2`, `UseAbsoluteTransform=False`, `1 mm` steps):
     - Drag past lower limit -> assert exact stop position, `blocked == True`, `interferences == 0`.
     - Drag past upper limit -> assert exact stop position, `blocked == True`, `interferences == 0`.
     - Attempt drag along locked non-DOF axes -> assert `0.00 mm` displacement.
     - Return the moving component to its nominal/mid-stroke position and save in isometric view.

---

## Phase 3: GB/T 4458 & GB/T 10609.2 Engineering Drawing ([Gate 2] + [Gate 4])

1. **Populate `$PRPSHEET` title-block properties on the assembly first**:
   - Set `"名称"`, `"代号"`, `"设计"`, `"设计日期"` (use compact padded format like `"  26.12.19"` so text fits cleanly inside narrow GB cells), `"材料"` (`"装配体"`), `"共X张"` (`"1"`), `"第X张"` (`"1"`), and `"质量"` (`'"SW-Mass@<AsmName>.SLDASM"'`), then save the assembly with the moving part strictly centered.
2. **Create GB First-Angle Views at True Scale**:
   - Open `gb_a3.drwdot` (or `gb_a4.drwdot`). Create Front View (`"*前视"`), project Top View directly **below** Front View, project Left View directly to the **right** of Front View (GB first-angle projection), and place an Isometric View (`"*等轴测"`, shaded with edges, e.g. `1:2` or `2:5`) in the upper-right corner.
   - **CRITICAL**: After creating all views, call `sh.SetScale(1.0, 1.0, False, False)`, set `UseSheetScale = True` on all orthographic views, and set `v_iso.UseSheetScale = False` + `v_iso.ScaleRatio = swk.sw_array((2.0, 5.0))`.
   - Enable Hidden Lines Visible (`SetDisplayMode3(False, 1, False, True)`) on orthographic views, and insert center marks (`AutoInsertCenterMarks2`) + centerlines (`swk.cv(drw, "InsertCenterLine2")`).
3. **Accurate Edge Picking & Desensitized Dimensions (GB/T 4458.4)**:
   - Extract real world transforms from the open assembly (`asm_xforms = swk.get_asm_xforms(asm)`) and map visible view edges via `swk.get_view_edges_in_sheet(view, asm_xforms)`.
   - Annotate only assembly-relevant dimensions: overall envelope (`L / W / H`), assembly/mounting dimensions (center distances, heights, inner span), and motion/stroke performance.
   - Keep dimension text as **clean pure numbers** in neat stepped tiers outside the contours. **Never append robotic parenthetical labels** (e.g., avoid `130 (支座中心距)`, `36 (导杆中心距)`).
4. **Bottom-Up GB BOM Table (GB/T 10609.2)**:
   - Call `swk.setup_gb_bom(v_front, bom_tpl)` to remove empty description columns, set headings `"序号" | "名称" | "材料" | "数量"`, bind column 2 to custom property `"材料"` (displays GB grades like `Q235`, `45 钢`, `6061 铝合金`), set `SetHeader(2, 1)` (header at bottom, item numbers ascending upward), match the `180 mm` title-block width, and flush-align directly atop the title block.
5. **Zero-Crossing Balloons (GB/T 4458.2)**:
   - Place one circular balloon per unique BOM item via `swk.add_balloon_at_point()` using exact exposed silhouette/edge click coordinates.
   - Align balloons cleanly in horizontal/vertical rows with zero duplicates, zero crossed leaders, and zero overlap with any dimension line or text.
6. **Technical Notes**: Add 2-4 concise engineering notes in the lower-left whitespace.
7. **[Gate 4 — MANDATORY Visual Self-Check]**:
   - Save `.SLDDRW`, export a PNG preview to the scratch directory (`drw.SaveAs3(png_path, 0, 1)`), and inspect the image with `read_file`.
   - Verify visually: true 1:1 scale, centered moving component, all required dimensions present and non-overlapping, exact count of unique balloons (`1..N`) with clean short leaders, flush bottom-up GB BOM with GB material names, and crisp centered title-block fields.
   - If ANY visual defect exists, fix the script, regenerate, and re-inspect the new PNG until 100% spotless.

---

## Phase 4: [Gate 5] Mandatory Packaging Prompt & Portability Verification

1. **[Gate 5 — MANDATORY Dual Prompt]**:
   - Before archiving, if either item is not yet explicitly confirmed by the user, **MUST** ask via `ask_question`:
     1. **Archive format** (`.zip`, `.rar`, uncompressed folder, or `.zip` + PDF drawing preview).
     2. **Save path** (if the user does not specify or leaves it unanswered, call `swk.resolve_output_dir(user_dir)` which automatically creates and saves to `D:\装配`).
2. **Lock-Free Archive + Cross-Folder Portability Test**:
   - Call `swk.pack_and_verify_portability(sw, src_dir, file_list, archive_path, entry_doc)`:
     - Closes all SolidWorks docs and asserts zero `~$*.SLD*` lock files exist.
     - Packages only the clean CAD files (no `.py` scripts, no PNG previews, no lock files).
     - Extracts the archive to an isolated temp directory, opens the drawing/assembly in SolidWorks, and asserts `err == 0` with 100% of dependencies resolving inside the temp folder.

---

## Phase 5: Concise Delivery Summary

Report to the user:
1. Clickable `file://` links to all deliverables (`.SLDPRT`, `.SLDASM`, `.SLDDRW`, and final archive).
2. Verified gate telemetry (total sketches with `ConstrainedStatus == 3`, mate count & 0 errors, tested travel stops & 0 interferences, visual drawing audit pass, and cross-folder portability pass).
3. Any intentionally skipped optional items or post-delivery notes in 1-2 lines.
