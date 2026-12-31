# DO328JET - v0.66 (2026-10-14): move the nose probes to the re-measured positions in nose_geom.py (AOA L/R, pitot L/R/STBY, TAT)
# without re-running build_nose.py (it rebuilds the whole nose detail set).  Each probe was built in a frame on its skin base point
# (origin = base, local Z = skin normal, local X = forward (pitot / TAT) or aft (AOA vane)): the object is re-placed in the same kind of
# frame at the new base point; its mesh is untouched (a pitot tube stays parallel to the datum: the normal only turns about the
# fuselage axis over a few cm).  Idempotent: obj['pos_v066'] holds the target; obj['pos_v065_matrix'] the old matrix (undo: MODE='undo').
import bpy, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
NG = {}; exec(open(SCR+r"\nose_geom.py", encoding="utf-8").read(), NG)
MODE = globals().get('MODE', 'apply'); R = {'moved': {}, 'warn': []}
fb = bpy.data.objects['FUS_Body']; dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(fb.evaluated_get(dg)); me.transform(fb.matrix_world)
BVH = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); bpy.data.meshes.remove(me)
def outward(p, n):
    ref = Vector((0.0, p.y, 2.0 if p.y > 1.9 else 1.85))
    if p.y < 1.9: ref = Vector((0.0, p.y+0.4, 1.85))
    return n if n.dot(p-ref) > 0 else -n
def radial(p):
    zc = 1.95+0.55*min(max((p.y-2.3)/2.2, 0.0), 1.0); return Vector((p.x, 0.0, p.z-zc)).normalized()
def snap(p):
    p = Vector(p); rd = radial(p); loc, n, i, d = BVH.ray_cast(p+rd*0.6, -rd, 1.2)
    if loc is None: loc, n, i, d = BVH.find_nearest(p)
    return loc, outward(loc, n.normalized())
def basis(n, fwd=Vector((0, -1, 0))):
    u = (fwd-n*fwd.dot(n)).normalized(); v = n.cross(u).normalized(); return u, v
def snap_avg(p, r=0.02):
    loc, n = snap(p); acc = Vector()
    for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r), (0, 0)):
        u, v = basis(n); l2, n2 = snap(loc+u*dx+v*dy); acc += n2
    return loc, acc.normalized()
def ray_down(x, y, z0=3.8):
    loc, n, i, d = BVH.ray_cast(Vector((x, y, z0)), Vector((0, 0, -1))); return loc, outward(loc, n.normalized())
def frame_matrix(origin, x, z):
    z = z.normalized(); x = (x-z*x.dot(z)).normalized(); y = z.cross(x)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = origin; return M
def mir(p, s): return (s*p[0], p[1], p[2])
JOBS = [('PROBE_Pitot_L', NG['PITOT_MAIN'], 'fwd'), ('PROBE_Pitot_R', mir(NG['PITOT_MAIN'], -1), 'fwd'), ('PROBE_Pitot_STBY', NG['PITOT_STBY'], 'fwd'),
        ('PROBE_AOA_L', NG['AOA'], 'aft'), ('PROBE_AOA_R', mir(NG['AOA'], -1), 'aft'), ('PROBE_TAT', NG['TAT'], 'tat')]
for name, p, kind in JOBS:
    o = bpy.data.objects.get(name)
    if o is None: R['warn'].append(name+' missing'); continue
    if MODE == 'undo':
        if 'pos_v065_matrix' in o:
            f_ = list(o['pos_v065_matrix']); o.matrix_world = Matrix([f_[0:4], f_[4:8], f_[8:12], f_[12:16]])
            del o['pos_v065_matrix']; del o['pos_v066']; R['moved'][name] = 'restored'
        continue
    if kind == 'tat': B, n = ray_down(p[0], p[1])
    else: B, n = snap_avg(p)
    u, v = basis(n)
    M = frame_matrix(B, -u if kind == 'aft' else u, n)
    old = o.matrix_world.copy()
    if 'pos_v065_matrix' not in o: o['pos_v065_matrix'] = [c for row in old for c in row]
    sc = old.to_scale()
    o.matrix_world = M @ Matrix.Diagonal((sc.x, sc.y, sc.z, 1.0))
    o['pos_v066'] = [round(c, 4) for c in B]
    R['moved'][name] = dict(old=[round(c, 4) for c in old.translation], new=[round(c, 4) for c in B], d_mm=round((B-old.translation).length*1000, 1),
                            turn_deg=round(old.to_3x3().col[2].normalized().angle(n)*57.2958, 2), children=[c.name for c in o.children])
result = R; MOVE_PROBES = R
