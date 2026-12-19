# SolidWorks Python COM Pitfall Atlas & GB/T Drafting Reference

## 1. Twelve High-Frequency SolidWorks `pywin32` COM Pitfalls

| # | Failure Mode / Symptom | Root Cause | Proven Fix (Implemented in `scripts/sw_kit.py`) |
| :--- | :--- | :--- | :--- |
| 1 | `TypeError: 'bool'/'tuple' object is not callable` or `(-2147352573, 'Member not found')` on 0-arg API calls | `pywin32` late-binding exposes many 0-arg COM methods as properties or callable `CDispatch` objects. | Wrap every 0-arg COM call in `sw_kit.cv(obj, attr)` (invokes only `MethodType`/`BuiltinMethodType`). Applies to `GetFaces`, `GetEdges`, `GetCurve`, `IsPlane`, `IsCircle`, `ActiveSketch`, `ModelToSketchTransform`, `ArrayData`, `ViewZoomtofit2`, `InsertCenterLine2`, `CreateSelectData`, `CreateBalloonOptions`, `BeginDrag`, `EndDrag`, `GetInterferences`, `Done`. |
| 2 | Script hangs on `AddDimension2` | SolidWorks opens the modal "Modify" input dialog when `swInputDimValOnCreate` (toggle `10`) is enabled. | Save/disable via `disable_dim_popup(sw)` and restore in `finally` via `restore_dim_popup(sw, old)`. |
| 3 | Equal-circle constraint silently ignored -> `ConstrainedStatus == 2` (under-defined) | SolidWorks API constraint name for Equal is **`"sgSAMELENGTH"`**, NOT `"sgEQUAL"`. | Always use `sw_kit.set_circles_equal(doc, circles)` (`"sgSAMELENGTH"`) and enforce `ConstrainedStatus == 3`. |
| 4 | Center rectangle on a planar model face is under-defined (`Status == 2`) | `CreateCenterRectangle` auto-constrains to Origin on reference planes, but NOT on model faces. | Find the center point in `ActiveSketch.GetSketchPoints2` and add `sgCOINCIDENT` to `"Point1@原点"`. |
| 5 | Holes on a planar model face land on the wrong axis or mirrored | `ModelToSketchTransform` local X/Y orientation varies by face normal. | Always transform 3D model coordinates and directions via `m2s_pt()` / `m2s_vec()` (row-vector multiply by 16-double `ArrayData`) and compute `hv_constraint()`. |
| 6 | Height dimension from circle center to Origin fails with `Status == 5` (no solution) | Point-to-point `AddDimension2` may create a diagonal distance instead of vertical distance. | Select the horizontal bottom model edge via `select_bottom_edge_of_face()` + circle center; line-to-point always creates a perpendicular vertical dimension. |
| 7 | `AddMate5` error code returns `1` | In `swAddMateError_e`, **`1` = `swAddMateError_NoError` (SUCCESS)**; `0` = `ErrorUnknown`. | Assert `mate is not None and err.value == 1`, then verify each mate feature via `GetErrorCode2(VARIANT(VT_BYREF\|VT_BOOL, False)) == 0`. |
| 8 | `Select4` fails with `DISP_E_PARAMNOTOPTIONAL` on components | `IEntity.Select4(Append, Data)` takes 2 args, while `IComponent2.Select4(Append, Data, ShowPopup)` takes 3 args. | Pass 3 args when selecting components (`comp.Select4(False, vt_nothing(), False)`). |
| 9 | Direct `comp.Transform2` write bypasses limit mates; single large drag jumps stops | `Transform2` overrides solver state; `DragOperator` requires incremental steps with `UseAbsoluteTransform = False`. | Use `sw_kit.drag_component_steps()` (`DragMode = 2`, `UseAbsoluteTransform = False`, `1 mm` steps) to verify true solver blocking at both limits and locked non-DOF axes. |
| 10 | Drawing views unexpectedly render at `1:2` instead of `1:1` | `CreateDrawViewFromModelView3` auto-adjusts the sheet scale to fit the model. | After creating all views, explicitly call `sh.SetScale(1.0, 1.0, False, False)`, set `UseSheetScale = True` on orthographic views, and set custom `ScaleRatio` on the isometric view. |
| 11 | `comp.Transform2` is `None` for components returned by `view.GetVisibleComponents()` | Drawing view components are lightweight proxies without assembly transforms, causing edge-picking coordinates to miss rotated/translated parts. | Read real world transforms from the open assembly via `get_asm_xforms(asm)` and chain `comp_xform -> view.ModelToViewTransform` via `get_view_edges_in_sheet()`. |
| 12 | `AutoBalloon5` misses cylindrical shafts, crosses dimensions, or attaches leaders to far endpoints | Cylindrical outlines in orthographic views are `SILHOUETTE` entities (type `3`), not standard `EDGE` entities; `Select4` on a full silhouette anchors to its start vertex. | Place balloons deterministically via `add_balloon_at_point()` clicking an exposed silhouette/edge coordinate on the sheet, and visually verify via exported PNG. |

---

## 2. GB/T Mechanical Drawing Quick Reference (GB/T 4458 & GB/T 10609.2)

- **Sheet & Projection**: GB A3 landscape (`420 x 297 mm`, `gb_a3.drwdot`), **First-Angle Projection (`第一角画法`)**: Top View strictly below Front View, Left View strictly to the right of Front View (strictly aligned), Isometric View (`1:2` or `2:5`, shaded with edges) in upper-right. Prefer `1:1` scale for orthographic views.
- **Line Types**: Thick solid outlines, thin dashed hidden lines (`HiddenLinesVisible`) to clarify internal bore/shaft fits, thin chain-dotted centerlines and center marks.
- **Assembly Dimensions (GB/T 4458.4)**: Include only overall envelope (`L / W / H`), assembly/mounting dimensions (center distances, datum heights, inner clearance), and motion/performance limits (effective stroke). Arrange in clean stepped tiers outside the geometry. Use pure numbers—never verbose parenthetical explanations.
- **Balloons (GB/T 4458.2)**: Every unique part numbered once, matching the BOM 1-to-1; aligned horizontally or vertically; zero crossed leaders; zero overlap with dimensions or outlines.
- **BOM Table (GB/T 10609.2)**: Flush atop the bottom-right GB title block, matching its `180 mm` width; **header row at the bottom, item numbers ascending upward (`SetHeader(2, 1)`)**; columns `"序号" | "名称" | "材料" | "数量"`; bind `"材料"` column to part custom property `"材料"` so GB designations (`Q235`, `45 钢`, `6061 铝合金`) appear instead of raw library names.

---

## 3. Anti-AI Desensitization Final Audit Checklist

- [ ] Every sketch in every `.SLDPRT` is 100% black (`ConstrainedStatus == 3`, zero `(-)` markers).
- [ ] Feature trees follow natural human modeling order with clean origin symmetry, construction geometry, `sgSAMELENGTH` equal constraints, and non-overlapping external dimensions.
- [ ] Repeated parts share a single `.SLDPRT` file in the assembly.
- [ ] All mate names are localized cleanly (no leftover English `LimitDistance1`), with zero errors/warnings.
- [ ] Drawing preview PNG inspected via `read_file`: clean 1:1 proportions, centered moving component, zero overlapping text/leaders, exact balloon count, bottom-up GB BOM with GB material designations, neatly centered title-block entries.
- [ ] Deliverable folder and archive contain ONLY clean CAD files (zero `.py` scripts, zero preview PNGs, zero `~$*.SLD*` lock files) and pass isolated cross-folder portability verification.
