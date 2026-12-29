"""example_case.py와 같은 외형·형상 목록을 Fusion case_lib로 만든다 (Task 7 확인용)."""
import json

import adsk.core
import adsk.fusion

# __LIB:agent_doc__
# __LIB:case_lib__

P = json.load(open(r"__PARAMS__", encoding="utf-8"))
STEP = r"__STEP__"
L, W, H, wall, r = P["L"], P["W"], P["H"], P["wall"], P["r"]


def pt(x, y, z):
    return adsk.core.Point3D.create(x / 10, y / 10, z / 10)


def mm(v):
    return adsk.core.ValueInput.createByReal(v / 10)


def rounded(comp, x0, y0, x1, y1, z0, z1, radius):
    """세로 모서리를 필렛한 상자 몸체."""
    pi = comp.constructionPlanes.createInput()
    pi.setByOffset(comp.xYConstructionPlane, mm(z0))
    sk = comp.sketches.add(comp.constructionPlanes.add(pi))
    sk.sketchCurves.sketchLines.addTwoPointRectangle(pt(x0, y0, 0), pt(x1, y1, 0))
    ext = comp.features.extrudeFeatures
    ins = ext.createInput(sk.profiles.item(0), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    ins.setDistanceExtent(False, mm(z1 - z0))
    body = ext.add(ins).bodies.item(0)
    edges = adsk.core.ObjectCollection.create()
    for e in body.edges:
        a, b = e.startVertex.geometry, e.endVertex.geometry
        if abs(a.x - b.x) < 1e-6 and abs(a.y - b.y) < 1e-6 and abs(a.z - b.z) > 1e-6:
            edges.add(e)
    fi = comp.features.filletFeatures.createInput()
    fi.edgeSetInputs.addConstantRadiusEdgeSet(edges, mm(radius), True)
    comp.features.filletFeatures.add(fi)
    return body


def run(_context):
    doc = new_agent_doc()
    design = adsk.fusion.Design.cast(adsk.core.Application.get().activeProduct)
    design.designType = adsk.fusion.DesignTypes.DirectDesignType
    root = design.rootComponent
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = "CASE_TRAY"
    outer = rounded(comp, 0, 0, L, W, 0, H, r)
    inner = rounded(comp, wall, wall, L - wall, W - wall, wall, H, r - wall)
    ins = comp.features.combineFeatures.createInput(outer, adsk.core.ObjectCollection.createWithArray([inner]))
    ins.operation = adsk.fusion.FeatureOperations.CutFeatureOperation
    comp.features.combineFeatures.add(ins)
    apply_features(comp, json.load(open(P["features_json"], encoding="utf-8")), P["floor_z"], wall)
    em = design.exportManager
    em.execute(em.createSTEPExportOptions(STEP, root))
    print("bodies", comp.bRepBodies.count)
