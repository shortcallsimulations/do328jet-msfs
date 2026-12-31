# probe: which object is hit through given pixels of a review view (background on the review copy)
import bpy, sys, json, math
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index('--') + 1:]; VJ, VIEW, PX = argv[0], argv[1], json.loads(argv[2])
cfg = json.load(open(VJ)); v = [x for x in cfg['views'] if x['name'] == VIEW][0]
sc = bpy.context.scene; sc.frame_set(v.get('frame', 0)); dg = bpy.context.evaluated_depsgraph_get()
eye = Vector(v.get('eye', cfg['eye'])); at = Vector(v['at'])
f = (at - eye).normalized(); r = f.cross(Vector((0, 0, 1)))
if r.length < 1e-6: r = Vector((1, 0, 0))
r.normalize(); u = r.cross(f).normalized()
W = 1600; H = int(round(1600 / v['aspect'])); t = math.tan(math.radians(v['hfov']) / 2)
out = []
for (px, py) in PX:
    sx = (px + 0.5) / W * 2 - 1; sy = 1 - (py + 0.5) / H * 2
    d = (f + r * sx * t + u * sy * t * H / W).normalized(); o = eye.copy(); hits = []
    for k in range(4):
        res = sc.ray_cast(dg, o, d)
        if not res[0]: break
        ob = res[4]; n = res[2]; ms = ob.material_slots[ob.data.polygons[res[3]].material_index].name if ob.type == 'MESH' and ob.material_slots else ''
        hits.append((ob.name, ms, [round(c, 4) for c in res[1]], round(n.dot(d), 3)))
        o = res[1] + d * 0.0005
    out.append({'px': [px, py], 'hits': hits})
print('PROBE', json.dumps(out))
