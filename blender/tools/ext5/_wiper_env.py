# DO328JET - wiper v2 design data (read-only, background): surface height maps in the LH wiper's park frame
#   h0(x, y)  : outer surface height (local z) under the park-frame point (x, y)          (rays along -Z from z = +0.4)
#   henv(x, y): max over the sweep 0..SWEEP of the surface height under the swept point R(theta) (x, y)
#   hit object id per cell at theta 0 (glass / skin / retainer / screws / other)
#   usage: blender -b <main.blend> --python _wiper_env.py -- <out.json>
import bpy, json, math, sys, time
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--')+1]
t0 = time.time(); bpy.context.scene.frame_set(0)
dg = bpy.context.evaluated_depsgraph_get()
WL = bpy.data.objects['FUS_Wiper_L']; M = WL.matrix_world.copy(); Mi = M.inverted()
SWEEP = max(abs(float(k)) for k in WL['anim_keys'])
lo = Vector((-0.2, 2.4, 2.4)); hi = Vector((1.3, 4.0, 3.5))
names = []
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or o.name.startswith(('BAKE_', 'CUT', 'REF_', 'FUS_Wiper', 'INT_', 'CKPT', 'CAB_')): continue
    cs = [c.name for c in o.users_collection]
    if any(c.startswith(('INT_', 'CAB_', 'CKPT')) for c in cs): continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    if all(any(b[i] >= lo[i] for b in bb) and any(b[i] <= hi[i] for b in bb) for i in range(3)):
        names.append(o.name)
V = []; P = []; owner = []
for k, n in enumerate(names):
    o = bpy.data.objects[n]; ev = o.evaluated_get(dg); me = ev.to_mesh(); Mo = o.matrix_world; b = len(V)
    V += [Mi @ (Mo @ v.co) for v in me.vertices]                 # straight into the wiper's local frame
    for p in me.polygons: P.append([b+i for i in p.vertices]); owner.append(k)
    ev.to_mesh_clear()
T = BVHTree.FromPolygons(V, P, all_triangles=False)
def surf(x, y):
    loc, nrm, fi, d = T.ray_cast(Vector((x, y, 0.4)), Vector((0, 0, -1)), 1.0)
    return (None, -1) if loc is None else (loc.z, owner[fi])
X0, X1, Y0, Y1, ST = -0.12, 0.80, -0.12, 0.42, 0.005
nx = int(round((X1-X0)/ST))+1; ny = int(round((Y1-Y0)/ST))+1
h0 = []; hid = []; henv = []
angs = [a*SWEEP/36.0 for a in range(37)]
for j in range(ny):
    y = Y0+j*ST; r0 = []; ri = []; re = []
    for i in range(nx):
        x = X0+i*ST
        z, k = surf(x, y); r0.append(None if z is None else round(z, 5)); ri.append(k)
        m = -9.0
        for a in angs:
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            zz, kk = surf(c*x-s*y, s*x+c*y)
            if zz is not None: m = max(m, zz)
        re.append(round(m, 5))
    h0.append(r0); hid.append(ri); henv.append(re)
json.dump({'names': names, 'grid': [X0, X1, Y0, Y1, ST], 'sweep': SWEEP, 'h0': h0, 'hid': hid, 'henv': henv,
           'mw': [list(r) for r in M], 'sec': round(time.time()-t0, 1)}, open(OUT, 'w'))
print('WIPER_ENV done', round(time.time()-t0, 1))
