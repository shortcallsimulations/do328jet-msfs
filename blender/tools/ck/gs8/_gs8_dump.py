# DO328JET gs8: background - optional patch, then dump world-space meshes of the glareshield area to JSON.  Never saves.
import bpy, sys, json
A = json.loads(sys.argv[sys.argv.index('--')+1]); out = {}
if A.get("patch"):
    g = {"__name__": "__gs8_patch__", "ARGS": A.get("patch_args", {})}
    exec(open(A["patch"], encoding="utf-8").read(), g); out["_patch"] = g.get("RESULT")
def dump(n, zmin=None):
    o = bpy.data.objects.get(n)
    if not o or o.type != 'MESH': return None
    mw = o.matrix_world
    V = [tuple(round(c, 5) for c in (mw @ v.co)) for v in o.data.vertices]
    F = [(list(p.vertices), p.material_index) for p in o.data.polygons]
    if zmin is not None:
        keep = set(i for i, v in enumerate(V) if v[2] > zmin)
        F = [f for f in F if all(i in keep for i in f[0])]
    return dict(V=V, F=F, mats=[m.name if m else None for m in o.data.materials])
for n in A["objects"]:
    out[n] = dump(n, A.get("zmin", {}).get(n))
json.dump(out, open(A["out"], "w"))
