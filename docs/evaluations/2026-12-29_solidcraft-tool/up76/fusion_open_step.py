"""0.76.0이 낸 STEP을 Fusion에서 열어 이름·몸체 수·부피를 읽는다. 사용: python open_step.py <step> <out.json>"""
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[3])
import run_fusion
SRC = r'''
import adsk.core, adsk.fusion, json
# __LIB:agent_doc__
def run(_context):
    doc = new_agent_doc()
    try:
        design = doc.products.itemByProductType("DesignProductType")
        design.designType = adsk.fusion.DesignTypes.DirectDesignType
        root = design.rootComponent
        im = adsk.core.Application.get().importManager
        im.importToTarget(im.createSTEPImportOptions(r"__STEP__"), root)
        out = {"top": [], "all_occ": root.allOccurrences.count}
        def walk(occ):
            n, v, a = 0, 0.0, 0.0
            for i in range(occ.bRepBodies.count):
                b = occ.bRepBodies.item(i)
                n += 1; v += b.volume * 1000; a += b.area * 100
            names = []
            for i in range(occ.childOccurrences.count):
                c = occ.childOccurrences.item(i)
                cn, cv, ca, cnames = walk(c)
                n += cn; v += cv; a += ca; names += [c.component.name] + cnames
            return n, v, a, names
        tops = [root.occurrences.item(i) for i in range(root.occurrences.count)]
        if len(tops) == 1 and tops[0].childOccurrences.count:   # STEP 최상위 조립 한 겹
            out["wrapper"] = tops[0].component.name
            tops = [tops[0].childOccurrences.item(i) for i in range(tops[0].childOccurrences.count)]
        for o in tops:
            n, v, a, names = walk(o)
            bb = o.boundingBox
            out["top"].append({"name": o.component.name, "occ": o.name, "bodies": n, "volume_mm3": round(v, 4), "area_mm2": round(a, 4),
                               "bbox_mm": [round(c * 10, 4) for c in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z, bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)],
                               "children": names})
        vp = adsk.core.Application.get().activeViewport
        vp.fit(); adsk.doEvents()
        vp.saveAsImageFile(r"__PNG__", 1600, 1000)
        print("OPEN:" + json.dumps(out))
    finally:
        doc.close(False)
'''
run_fusion.ensure_fusion(); run_fusion.guard()
out = run_fusion.run_script(run_fusion.inline_libs(SRC).replace("__STEP__", str(Path(sys.argv[1]).resolve())).replace("__PNG__", str(Path(sys.argv[2]).with_suffix(".png").resolve())))
line = next(l for l in out.splitlines() if l.startswith("OPEN:"))
Path(sys.argv[2]).write_text(json.dumps(json.loads(line[5:]), ensure_ascii=False, indent=1), encoding="utf-8")
d = json.loads(line[5:]); print(d.get("wrapper"), d["all_occ"], len(d["top"]))
for t in d["top"]: print(t["name"], t["occ"], t["bodies"], t["volume_mm3"], t["children"][:4], len(t["children"]))
