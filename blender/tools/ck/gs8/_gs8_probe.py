# DO328JET gs8: background probe - optional patch, then ray picks through view pixels.  Never saves.
#   blender -b <blend> --python _gs8_probe.py -- "<json>"  json: {"out": file.json, "patch": .py, "patch_args": {}, "views": [view...],
#   "picks": {view_name: [[u, v], ...]}}   (view = same dict as _gs8_rend.py: M cam->world, lens, sensor, rx, ry)
import bpy, sys, json
from mathutils import Matrix, Vector
A = json.loads(sys.argv[sys.argv.index('--')+1]); out = {}
if A.get("patch"):
    g = {"__name__": "__gs8_patch__", "ARGS": A.get("patch_args", {})}
    exec(open(A["patch"], encoding="utf-8").read(), g); out["patch"] = g.get("RESULT")
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
hide = tuple(A.get("hide", []))
for v in A["views"]:
    M = Matrix(v["M"]); C = M.translation; W, H = v["rx"], v["ry"]; f = v["lens"]/v.get("sensor", 36.0)*W
    res = []
    for (u, vv) in A["picks"].get(v["name"], []):
        d = M.to_3x3() @ Vector(((u-W/2)/f, -(vv-H/2)/f, -1.0)); d.normalize()
        o = C.copy(); hits = []
        for _ in range(6):
            ok, loc, nrm, idx, ob, mx = sc.ray_cast(dg, o, d)
            if not ok: break
            mat = None
            try:
                me = ob.evaluated_get(dg).data; mi = me.polygons[idx].material_index; mat = me.materials[mi].name if me.materials[mi] else None
            except Exception: pass
            hits.append([ob.name, mat, [round(c, 4) for c in loc]])
            if not (hide and ob.name.startswith(hide)): break
            o = loc+d*1e-4
        res.append([[u, vv], hits])
    out[v["name"]] = res
json.dump(out, open(A["out"], "w"), indent=1)
