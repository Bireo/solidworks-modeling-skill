"""
sw_kit.py - Production-tested SolidWorks Python COM (pywin32) toolkit.

Encapsulates all low-level COM quirks, coordinate transforms, human-style sketch
helpers, physical assembly mates, DragOperator motion verification, GB/T 4458 &
GB/T 10609.2 drawing utilities, and portable archive verification so any LLM
can reliably deliver 100-point SolidWorks work with zero API pitfalls.
"""

import os
import math
import types
import shutil
import zipfile
import tempfile
import win32com.client
from win32com.client import VARIANT
import pythoncom

MM = 1e-3

# Document types
swDocPART = 1
swDocASSEMBLY = 2
swDocDRAWING = 3

# End conditions
swEndCondBlind = 0
swEndCondThroughAll = 1
swEndCondMidPlane = 6

# Save / Open options
swOpenDocOptions_Silent = 1
swSaveAsCurrentVersion = 0
swSaveAsOptions_Silent = 1

# User preference toggles
swInputDimValOnCreate = 10

# Mate types & alignment
swMateCOINCIDENT = 0
swMateCONCENTRIC = 1
swMateDISTANCE = 5
swMateAlignALIGNED = 0
swMateAlignANTI_ALIGNED = 1
swMateAlignCLOSEST = 2
swAddMateError_NoError = 1

# BOM constants
swBomType_TopLevelOnly = 1
swNumberingType_Detailed = 1
swBOMConfigurationAnchor_BottomRight = 4

DEFAULT_ARCHIVE_DIR = r"D:\装配"
DEFAULT_MAT_DB = "solidworks materials.sldmat"
IDENTITY_XFORM = (
    1.0, 0.0, 0.0,
    0.0, 1.0, 0.0,
    0.0, 0.0, 1.0,
    0.0, 0.0, 0.0,
    1.0, 0.0, 0.0, 0.0,
)


# ---------------------------------------------------------------------------
# 1. Core COM & Environment Helpers
# ---------------------------------------------------------------------------
def cv(obj, attr):
    """Safely invoke a 0-arg COM method or return a pywin32 property/CDispatch."""
    v = getattr(obj, attr)
    return v() if isinstance(v, (types.MethodType, types.BuiltinMethodType)) else v


def vt_nothing():
    return VARIANT(pythoncom.VT_DISPATCH, None)


def sw_array(values):
    return VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, tuple(float(x) for x in values))


def get_sw(visible=True):
    """Attach to running SolidWorks instance or launch one cleanly."""
    try:
        sw = win32com.client.GetActiveObject("SldWorks.Application")
    except Exception:
        sw = win32com.client.Dispatch("SldWorks.Application")
    sw.Visible = visible
    return sw


def probe_environment(sw=None):
    """Inspect local SolidWorks version, GB templates, material DBs, and BOM templates."""
    sw = sw or get_sw()
    rev = cv(sw, "RevisionNumber")
    mat_dbs = list(cv(sw, "GetMaterialDatabases") or [])
    tpl_candidates = []
    for root in (r"C:\ProgramData\SOLIDWORKS",):
        if os.path.exists(root):
            for dirpath, _, filenames in os.walk(root):
                if os.path.basename(dirpath).lower() == "templates":
                    for fn in filenames:
                        if fn.lower().endswith((".prtdot", ".asmdot", ".drwdot")):
                            tpl_candidates.append(os.path.join(dirpath, fn))
    bom_templates = set()
    for db in mat_dbs:
        lang_dir = os.path.dirname(os.path.dirname(db))
        if os.path.exists(lang_dir):
            for fn in os.listdir(lang_dir):
                if fn.lower().endswith(".sldbomtbt"):
                    bom_templates.add(os.path.join(lang_dir, fn))
    return {
        "revision": rev,
        "templates": sorted(tpl_candidates),
        "material_dbs": mat_dbs,
        "bom_templates": sorted(bom_templates),
    }


def disable_dim_popup(sw):
    """Disable 'Input dimension value on create' modal popup; return previous value."""
    old = sw.GetUserPreferenceToggle(swInputDimValOnCreate)
    sw.SetUserPreferenceToggle(swInputDimValOnCreate, False)
    return old


def restore_dim_popup(sw, old_value):
    sw.SetUserPreferenceToggle(swInputDimValOnCreate, old_value)


# ---------------------------------------------------------------------------
# 2. Coordinate Transform & Human-Style Sketch Helpers
# ---------------------------------------------------------------------------
def apply_xform(pt, arr):
    """Row-vector multiply pt=(x,y,z) by SolidWorks 16-double MathTransform array."""
    x, y, z = pt[0], pt[1], pt[2]
    return (
        x * arr[0] + y * arr[3] + z * arr[6] + arr[9],
        x * arr[1] + y * arr[4] + z * arr[7] + arr[10],
        x * arr[2] + y * arr[5] + z * arr[8] + arr[11],
    )


def m2s_pt(doc, x, y, z):
    """Transform 3D model point (meters) into active 2D sketch coordinates."""
    sk = cv(doc.SketchManager, "ActiveSketch")
    a = cv(cv(sk, "ModelToSketchTransform"), "ArrayData")
    sx = x * a[0] + y * a[3] + z * a[6] + a[9]
    sy = x * a[1] + y * a[4] + z * a[7] + a[10]
    return (sx, sy, 0.0)


def m2s_vec(doc, vx, vy, vz):
    """Transform 3D model direction vector into active 2D sketch coordinates."""
    sk = cv(doc.SketchManager, "ActiveSketch")
    a = cv(cv(sk, "ModelToSketchTransform"), "ArrayData")
    return (
        vx * a[0] + vy * a[3] + vz * a[6],
        vx * a[1] + vy * a[4] + vz * a[7],
        vx * a[2] + vy * a[5] + vz * a[8],
    )


def hv_constraint(vx, vy):
    """Return 'sgHORIZONTAL2D' or 'sgVERTICAL2D' matching a transformed sketch direction."""
    return "sgHORIZONTAL2D" if abs(vx) >= abs(vy) else "sgVERTICAL2D"


def select_by_id(doc, name, typ, x=0.0, y=0.0, z=0.0, append=False, mark=0):
    return doc.Extension.SelectByID2(name, typ, x, y, z, append, mark, vt_nothing(), 0)


def select_origin(doc, append=True):
    """Select sketch Origin cleanly on Chinese or English SolidWorks templates."""
    for name, typ in (
        ("Point1@原点", "EXTSKETCHPOINT"),
        ("原点", "EXTSKETCHPOINT"),
        ("Point1@Origin", "EXTSKETCHPOINT"),
    ):
        if select_by_id(doc, name, typ, 0.0, 0.0, 0.0, append=append):
            return True
    return False


def select_face_by_normal_and_coord(part, normal, coord_idx, target_val, tol=1e-4, append=False):
    """Deterministically select a planar model face by unit normal and plane coordinate."""
    bodies = part.GetBodies2(0, True) or []
    for body in bodies:
        for face in (cv(body, "GetFaces") or []):
            surf = cv(face, "GetSurface")
            if not cv(surf, "IsPlane"):
                continue
            fn = cv(face, "Normal")
            if fn[0] * normal[0] + fn[1] * normal[1] + fn[2] * normal[2] > 0.99:
                params = cv(surf, "PlaneParams")
                root = (params[3], params[4], params[5])
                if abs(root[coord_idx] - target_val) < tol:
                    face.Select4(append, vt_nothing())
                    return face
    raise RuntimeError(f"Planar face not found: normal={normal}, coord[{coord_idx}]={target_val}")


def select_bottom_edge_of_face(face, y_val=0.0, tol=1e-4, append=True):
    """Select horizontal model edge at y==y_val so vertical height dims never turn diagonal."""
    for edge in (cv(face, "GetEdges") or []):
        curve = cv(edge, "GetCurve")
        if not cv(curve, "IsLine"):
            continue
        p1 = cv(cv(edge, "GetStartVertex"), "GetPoint")
        p2 = cv(cv(edge, "GetEndVertex"), "GetPoint")
        if abs(p1[1] - y_val) < tol and abs(p2[1] - y_val) < tol:
            edge.Select4(append, vt_nothing())
            return edge
    raise RuntimeError(f"Horizontal edge at y={y_val} not found on face")


def add_dim_and_set(doc, tx, ty, tz=0.0, val_m=None):
    """Create a smart dimension at (tx, ty, tz) and optionally set exact meter value."""
    dd = doc.AddDimension2(tx, ty, tz)
    if dd is None:
        raise RuntimeError(f"AddDimension2 returned None at ({tx}, {ty}, {tz})")
    if val_m is not None:
        dim = dd.GetDimension2(0)
        if dim is not None:
            dim.SystemValue = val_m
    return dd


def set_circles_equal(doc, circles):
    """Apply SolidWorks 'Equal' constraint using the real API string 'sgSAMELENGTH'."""
    doc.ClearSelection2(True)
    for i, c in enumerate(circles):
        c.Select4(i > 0, vt_nothing())
    doc.SketchAddConstraints("sgSAMELENGTH")


def set_material_and_props(doc, sw_mat_name, gb_mat_label, part_label, mat_db=DEFAULT_MAT_DB):
    """Apply physical SW library material AND GB custom properties for BOM/title block."""
    doc.SetMaterialPropertyName2("", mat_db, sw_mat_name)
    cpm = doc.Extension.CustomPropertyManager("")
    cpm.Add3("名称", 30, part_label, 2)
    cpm.Add3("材料", 30, gb_mat_label, 2)
    doc.ForceRebuild3(False)


def check_part_health(doc, part_name, expected_box_mm=None, tol_mm=0.05, raise_on_fail=True):
    """
    Gate 1 hard validator:
    - Every sketch MUST have ConstrainedStatus == 3 (100% fully defined, all black)
    - Every feature MUST have GetErrorCode2 == 0
    - Optional bounding box assertion against expected_box_mm=(dx, dy, dz)
    """
    feat = doc.FirstFeature
    failures = []
    sketches = []
    while feat is not None:
        ft = feat.GetTypeName2
        fn = feat.Name
        is_warn = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_BOOL, False)
        try:
            ec = feat.GetErrorCode2(is_warn)
        except Exception:
            ec = 0
        if ec != 0:
            failures.append(f"Feature '{fn}' ({ft}) error={ec}")
        if ft == "ProfileFeature":
            sk = feat.GetSpecificFeature2
            st = sk.GetConstrainedStatus
            sketches.append((fn, st))
            if st != 3:
                failures.append(f"Sketch '{fn}' ConstrainedStatus={st} (MUST be 3=FullyDefined)")
        feat = feat.GetNextFeature

    box = doc.GetPartBox(True)
    dx, dy, dz = (box[3] - box[0]) * 1000, (box[4] - box[1]) * 1000, (box[5] - box[2]) * 1000
    if expected_box_mm is not None:
        for axis, actual, exp in zip(("X", "Y", "Z"), (dx, dy, dz), expected_box_mm):
            if exp is not None and abs(actual - exp) > tol_mm:
                failures.append(f"Box {axis}={actual:.3f}mm != expected {exp:.3f}mm")

    mp = doc.Extension.CreateMassProperty
    report = {
        "part": part_name,
        "sketches": sketches,
        "box_mm": (round(dx, 3), round(dy, 3), round(dz, 3)),
        "density": round(mp.Density, 1) if mp else None,
        "volume_mm3": round(mp.Volume * 1e9, 2) if mp else None,
        "mass_g": round(mp.Mass * 1000, 2) if mp else None,
        "failures": failures,
    }
    if failures and raise_on_fail:
        raise AssertionError(f"[Gate 1 FAILED] {part_name}: " + "; ".join(failures))
    return report


def save_part_iso(sw, doc, full_path, close_after=True):
    doc.ClearSelection2(True)
    doc.ShowNamedView2("*等轴测", 7)
    cv(doc, "ViewZoomtofit2")
    doc.ForceRebuild3(False)
    if os.path.exists(full_path):
        os.remove(full_path)
    rc = doc.SaveAs3(full_path, swSaveAsCurrentVersion, swSaveAsOptions_Silent)
    if rc != 0 or not os.path.exists(full_path):
        raise RuntimeError(f"SaveAs3 failed for {full_path}: rc={rc}")
    if close_after:
        sw.CloseDoc(doc.GetTitle)
    return full_path


# ---------------------------------------------------------------------------
# 3. Physical Assembly, Mate & DragOperator Verification Helpers
# ---------------------------------------------------------------------------
def set_transform(comp, rot_y_deg=0.0, tx=0.0, ty=0.0, tz=0.0):
    """Set component MathTransform cleanly without MathUtility COM issues."""
    rad = math.radians(rot_y_deg)
    c, s = math.cos(rad), math.sin(rad)
    arr = (
        c, 0.0, -s,
        0.0, 1.0, 0.0,
        s, 0.0, c,
        tx, ty, tz,
        1.0, 0.0, 0.0, 0.0,
    )
    xf = comp.Transform2
    xf.ArrayData = sw_array(arr)
    comp.Transform2 = xf


def find_planar_face(comp, local_normal, coord_idx, target_val, tol=1e-4):
    """Find a planar face on a component instance using its local coordinates."""
    for body in (comp.GetBodies2(0) or []):
        for face in (cv(body, "GetFaces") or []):
            surf = cv(face, "GetSurface")
            if not cv(surf, "IsPlane"):
                continue
            fn = cv(face, "Normal")
            if fn[0] * local_normal[0] + fn[1] * local_normal[1] + fn[2] * local_normal[2] > 0.99:
                params = cv(surf, "PlaneParams")
                if abs(params[3 + coord_idx] - target_val) < tol:
                    return face
    raise RuntimeError(f"Planar face not found on {comp.Name2}: n={local_normal}, val={target_val}")


def find_cyl_face(comp, local_pt, diameter_mm, axis_check=None, tol=2e-4):
    """Find a cylindrical face on a component instance using local point and diameter."""
    target_r = (diameter_mm * MM) / 2.0
    for body in (comp.GetBodies2(0) or []):
        for face in (cv(body, "GetFaces") or []):
            surf = cv(face, "GetSurface")
            if not cv(surf, "IsCylinder"):
                continue
            ox, oy, oz, ax, ay, az, r = cv(surf, "CylinderParams")[:7]
            if abs(r - target_r) > tol:
                continue
            if axis_check is not None:
                if abs(ax * axis_check[0] + ay * axis_check[1] + az * axis_check[2]) < 0.99:
                    continue
            dx, dy, dz = local_pt[0] - ox, local_pt[1] - oy, local_pt[2] - oz
            proj = dx * ax + dy * ay + dz * az
            dist = math.sqrt((dx - proj * ax) ** 2 + (dy - proj * ay) ** 2 + (dz - proj * az) ** 2)
            if dist < tol:
                return face
    raise RuntimeError(f"Cylinder face not found on {comp.Name2}: pt={local_pt}, D={diameter_mm}")


def add_mate(asm_doc, e1, e2, mate_type, align=swMateAlignCLOSEST, flip=False,
             dist=0.0, dist_max=0.0, dist_min=0.0, lock_rot=False, label=""):
    """Add assembly mate and assert status == 1 (swAddMateError_NoError)."""
    asm_doc.ClearSelection2(True)
    sd = cv(cv(asm_doc, "SelectionManager"), "CreateSelectData")
    sd.Mark = 1
    if not (e1.Select4(False, sd) and e2.Select4(True, sd)):
        raise RuntimeError(f"Failed to select entities for mate [{label}]")
    err = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    mate = asm_doc.AddMate5(
        mate_type, align, flip,
        dist, dist_max, dist_min,
        1.0, 1.0, 0.0, 0.0, 0.0,
        False, lock_rot, 0, err,
    )
    asm_doc.ClearSelection2(True)
    if mate is None or err.value != swAddMateError_NoError:
        raise RuntimeError(f"Mate failed [{label}]: mate={mate}, status={err.value}")
    return mate


def localize_limit_mate_names(asm_doc):
    """Rename English API mate names (e.g. LimitDistance1) to Chinese GUI equivalents."""
    idx = 1
    feat = asm_doc.FirstFeature
    while feat is not None:
        if feat.GetTypeName2 == "MateGroup":
            sub = feat.GetFirstSubFeature
            while sub is not None:
                if sub.GetTypeName2 == "MateLimitDistanceDim" and sub.Name.startswith("LimitDistance"):
                    sub.Name = f"限制距离{idx}"
                    idx += 1
                sub = sub.GetNextSubFeature
        feat = feat.GetNextFeature


def check_mate_errors(asm_doc):
    """Return list of (name, type, err_code, is_warn) for any faulty mate."""
    bad = []
    feat = asm_doc.FirstFeature
    while feat is not None:
        if feat.GetTypeName2 == "MateGroup":
            sub = feat.GetFirstSubFeature
            while sub is not None:
                is_warn = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_BOOL, False)
                ec = sub.GetErrorCode2(is_warn)
                if ec != 0 or is_warn.value:
                    bad.append((sub.Name, sub.GetTypeName2, ec, is_warn.value))
                sub = sub.GetNextSubFeature
        feat = feat.GetNextFeature
    return bad


def check_interferences(asm_doc):
    """Run native SolidWorks Interference Detection; return interference count."""
    idm = asm_doc.InterferenceDetectionManager
    idm.TreatCoincidenceAsInterference = False
    idm.TreatSubAssembliesAsComponents = True
    idm.IncludeMultibodyPartInterferences = True
    idm.MakeInterferingPartsTransparent = False
    idm.CreateFastenersFolder = False
    idm.IgnoreHiddenBodies = True
    itf = cv(idm, "GetInterferences")
    cnt = len(itf) if itf else 0
    cv(idm, "Done")
    return cnt


def drag_component_steps(asm_doc, comp, dx_mm, dy_mm, dz_mm, n_steps):
    """
    Simulate real continuous mouse-dragging using IDragOperator (DragMode=2,
    UseAbsoluteTransform=False). Returns (final_bbox_meters, blocked_by_limit).
    """
    drag_op = cv(asm_doc, "GetDragOperator")
    drag_op.AddComponent(comp, False)
    drag_op.DragMode = 2
    drag_op.UseAbsoluteTransform = False
    drag_op.DynamicClearanceEnabled = False
    drag_op.CollisionDetectionEnabled = False
    cv(drag_op, "BeginDrag")
    blocked = False
    for _ in range(n_steps):
        xf = comp.Transform2
        xf.ArrayData = sw_array((1, 0, 0, 0, 1, 0, 0, 0, 1, dx_mm * MM, dy_mm * MM, dz_mm * MM, 1, 0, 0, 0))
        if not drag_op.Drag(xf):
            blocked = True
            break
    cv(drag_op, "EndDrag")
    return comp.GetBox(False, False), blocked


# ---------------------------------------------------------------------------
# 4. GB/T 4458 & GB/T 10609.2 Engineering Drawing Helpers
# ---------------------------------------------------------------------------
def get_asm_xforms(asm_doc):
    """Collect real world transforms keyed by component short name (since drawing view comp.Transform2 is None)."""
    xforms = {}
    for c in (asm_doc.GetComponents(False) or []):
        xf = c.Transform2
        if xf is not None:
            xforms[c.Name2] = cv(xf, "ArrayData")
    return xforms


def m2v_pt(view, world_pt):
    a = cv(cv(view, "ModelToViewTransform"), "ArrayData")
    p = apply_xform(world_pt, a)
    return (p[0], p[1])


def get_view_edges_in_sheet(view, asm_xforms):
    """Map every visible edge from component-local -> assembly-world -> sheet coordinates."""
    a_view = cv(cv(view, "ModelToViewTransform"), "ArrayData")
    scale = math.sqrt(a_view[0] ** 2 + a_view[1] ** 2 + a_view[2] ** 2)
    results = []
    for comp in (cv(view, "GetVisibleComponents") or []):
        a_comp = asm_xforms.get(comp.Name2.split("/")[-1], IDENTITY_XFORM)
        for ent in (view.GetVisibleEntities2(comp, 1) or []):
            try:
                curve = cv(ent, "GetCurve")
                if cv(curve, "IsLine"):
                    sv, ev = cv(ent, "GetStartVertex"), cv(ent, "GetEndVertex")
                    if sv is None or ev is None:
                        continue
                    p1 = apply_xform(apply_xform(cv(sv, "GetPoint"), a_comp), a_view)
                    p2 = apply_xform(apply_xform(cv(ev, "GetPoint"), a_comp), a_view)
                    results.append(("line", ent, comp.Name2, (p1[0], p1[1]), (p2[0], p2[1]), None, 0.0))
                elif cv(curve, "IsCircle"):
                    cp = cv(curve, "CircleParams")
                    sc = apply_xform(apply_xform((cp[0], cp[1], cp[2]), a_comp), a_view)
                    results.append(("circle", ent, comp.Name2, None, None, (sc[0], sc[1]), cp[6] * scale))
            except Exception:
                continue
    return results


def pick_line_edge(edges, comp_substr, orient, target_val, tol=1.5 * MM, min_len=3.0 * MM):
    best, best_len = None, -1.0
    for kind, ent, cname, p1, p2, _, _ in edges:
        if kind != "line" or (comp_substr and comp_substr not in cname):
            continue
        dx, dy = abs(p2[0] - p1[0]), abs(p2[1] - p1[1])
        length = math.hypot(dx, dy)
        if length < min_len:
            continue
        if orient == "V" and dx < 0.3 * MM and abs(p1[0] - target_val) < tol and length > best_len:
            best, best_len = ent, length
        elif orient == "H" and dy < 0.3 * MM and abs(p1[1] - target_val) < tol and length > best_len:
            best, best_len = ent, length
    return best


def pick_circle_edge(edges, comp_substr, target_xy, target_r, tol_pos=2.0 * MM, tol_r=0.8 * MM):
    best, best_d = None, 1e9
    for kind, ent, cname, _, _, csh, r in edges:
        if kind != "circle" or (comp_substr and comp_substr not in cname):
            continue
        if abs(r - target_r) > tol_r:
            continue
        d = math.hypot(csh[0] - target_xy[0], csh[1] - target_xy[1])
        if d < tol_pos and d < best_d:
            best, best_d = ent, d
    return best


def add_drw_dim(drw, e1, e2, tx, ty, prefix="", suffix=""):
    if e1 is None or e2 is None:
        raise RuntimeError("Missing edge for drawing dimension")
    drw.ClearSelection2(True)
    e1.Select4(False, vt_nothing())
    e2.Select4(True, vt_nothing())
    dd = drw.AddDimension2(tx, ty, 0.0)
    if dd is None:
        raise RuntimeError(f"AddDimension2 failed at ({tx*1000:.1f}, {ty*1000:.1f})")
    if prefix:
        dd.SetText(1, prefix)
    if suffix:
        dd.SetText(2, suffix)
    drw.ClearSelection2(True)
    return dd


def setup_gb_bom(view, bom_tpl, anchor_x_mm=415.0, anchor_y_mm=61.0,
                 col_widths_mm=(20.0, 68.0, 62.0, 30.0)):
    """Insert a GB/T 10609.2 bottom-up BOM stacked flush above the title block."""
    bom = view.InsertBomTable4(
        False, anchor_x_mm * MM, anchor_y_mm * MM,
        swBOMConfigurationAnchor_BottomRight,
        swBomType_TopLevelOnly, "", bom_tpl,
        False, swNumberingType_Detailed, False,
    )
    if bom is None:
        raise RuntimeError("InsertBomTable4 returned None")
    for c in range(bom.ColumnCount - 1, -1, -1):
        title = bom.Text(0, c)
        if "说明" in title or "DESCRIPTION" in title.upper():
            bom.DeleteColumn2(c, True)
    for idx, heading in enumerate(("序号", "名称", "材料", "数量")):
        if idx < bom.ColumnCount:
            bom.SetColumnTitle2(idx, heading, True)
    if bom.ColumnCount >= 3:
        bom.SetColumnCustomProperty(2, "材料")
    try:
        bom.SetHeader(2, 1)  # swTableHeader_Bottom (GB/T 10609.2)
    except Exception:
        pass
    for idx, w in enumerate(col_widths_mm):
        if idx < bom.ColumnCount:
            bom.SetColumnWidth(idx, w * MM, 0)
    cv(bom, "GetAnnotation").SetPosition2(anchor_x_mm * MM, anchor_y_mm * MM, 0.0)
    return bom


def add_balloon_at_point(drw, view_name, click_xy_mm, balloon_xy_mm, entity_types=("SILHOUETTE", "EDGE", "FACE")):
    """Insert a single clean GB/T 4458.2 circular BOM balloon anchored at an exact sheet point."""
    drw.ClearSelection2(True)
    drw.ActivateView(view_name)
    picked = False
    for et in entity_types:
        if drw.Extension.SelectByID2("", et, click_xy_mm[0] * MM, click_xy_mm[1] * MM, 0.0, False, 0, vt_nothing(), 0):
            picked = True
            break
    if not picked:
        raise RuntimeError(f"Failed to pick entity at {click_xy_mm} in {view_name}")
    b_opts = cv(drw.Extension, "CreateBalloonOptions")
    b_opts.Style = 1
    b_opts.Size = 2
    b_opts.UpperTextContent = 1
    nb = drw.Extension.InsertBOMBalloon2(b_opts)
    if nb is None:
        raise RuntimeError(f"InsertBOMBalloon2 failed at {click_xy_mm}")
    cv(nb, "GetAnnotation").SetPosition2(balloon_xy_mm[0] * MM, balloon_xy_mm[1] * MM, 0.0)
    drw.ClearSelection2(True)
    return nb


# ---------------------------------------------------------------------------
# 5. Portable Packaging & Cross-Folder Dependency Verification (Gate 5)
# ---------------------------------------------------------------------------
def resolve_output_dir(user_dir=None):
    """Return user_dir if provided, otherwise create and return D:\\装配."""
    target = (user_dir or "").strip() or DEFAULT_ARCHIVE_DIR
    os.makedirs(target, exist_ok=True)
    return target


def pack_and_verify_portability(sw, src_dir, filenames, zip_path, entry_filename, entry_doc_type=swDocDRAWING):
    """
    Gate 5 packager & verifier:
    1. Close all SolidWorks docs and assert zero ~$ lock files.
    2. Write clean flat zip archive containing exact filenames.
    3. Extract to an isolated temp folder, open entry_filename in SolidWorks,
       and assert err==0 + 100% same-folder relative dependency resolution.
    """
    sw.CloseAllDocuments(True)
    locks = [f for f in os.listdir(src_dir) if f.startswith("~$")]
    if locks:
        raise RuntimeError(f"SolidWorks temp lock files still exist: {locks}")

    os.makedirs(os.path.dirname(os.path.abspath(zip_path)), exist_ok=True)
    if os.path.exists(zip_path):
        os.remove(zip_path)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fn in filenames:
            fp = os.path.join(src_dir, fn)
            if not os.path.exists(fp):
                raise FileNotFoundError(f"Missing deliverable file: {fp}")
            zf.write(fp, arcname=fn)

    tmp_dir = tempfile.mkdtemp(prefix="sw_portability_")
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(tmp_dir)
        entry_path = os.path.join(tmp_dir, entry_filename)
        e = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
        w = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
        doc = sw.OpenDoc6(entry_path, entry_doc_type, swOpenDocOptions_Silent, "", e, w)
        if doc is None or e.value != 0:
            raise RuntimeError(f"Cross-folder open failed: err={e.value}, warn={w.value}")
        deps = doc.GetDependencies2(True, True, False) or ()
        resolved = []
        for i in range(0, len(deps), 2):
            dep_path = deps[i + 1]
            same_dir = os.path.normcase(os.path.dirname(dep_path)) == os.path.normcase(tmp_dir)
            resolved.append((deps[i], dep_path, same_dir))
            if not same_dir:
                raise AssertionError(f"Broken/external dependency detected: {deps[i]} -> {dep_path}")
        sw.CloseAllDocuments(True)
        return {
            "zip_path": zip_path,
            "size_kb": round(os.path.getsize(zip_path) / 1024.0, 1),
            "file_count": len(filenames),
            "dependencies_verified": len(resolved),
            "portable": True,
        }
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
