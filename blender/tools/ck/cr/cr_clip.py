# DO328JET cockpit rebuild step 2 - after the interior lift, pull every lifted vertex that now lies in / beyond the windshield glass back to
# 3 mm aft of the glass's inner surface, along +STA at constant BL / WL (the glareshield deck front, its crest near the A-posts, end pieces).
# Plane: inner glass surface through E0 (0.834, 3.479, 2.847), normal nW (-0.5057, 0.5831, -0.6358) (LH; RH mirrored); only vertices above the
# glass bottom edge zb(|BL|) = 2.836 + 0.0142 (|BL| - 0.06) and |BL| 0.03 .. 0.86.  Tags objects with ['cr_clip'] = vertex count.
import bpy, json
from mathutils import Vector
D = bpy.data
E0 = Vector((0.834, 3.479, 2.847)); nW = Vector((-0.5057, 0.5831, -0.6358)).normalized(); SMIN = 0.003
def zb(x): return 2.836 + 0.0142 * (x - 0.06)
R = {}
for o in D.objects:
    if o.get('cr_dz') is None or o.type != 'MESH' or o.get('cr_clip') is not None: continue
    M = o.matrix_world; bb = [M @ Vector(c) for c in o.bound_box]
    if min(b.y for b in bb) > 3.7 or max(b.z for b in bb) < 2.80: continue
    Mi = M.inverted(); me = o.data; hit = []
    for v in me.vertices:
        P = M @ v.co; x = abs(P.x)
        if x < 0.03 or x > 0.86 or P.y > 3.7 or P.z < zb(x): continue
        s = (Vector((x, P.y, P.z)) - E0).dot(nW)
        if s < SMIN: hit.append((v.index, (SMIN - s) / nW.y))
    if not hit: continue
    if me.users > 1: o.data = me = me.copy()
    for i, dy in hit:
        P = M @ me.vertices[i].co; P.y += dy; me.vertices[i].co = Mi @ P
    me.update(); o['cr_clip'] = len(hit); R[o.name] = [len(hit), round(max(d for _, d in hit), 4)]
bpy.context.view_layer.update()
json.dump(R, open(r"C:\dev\do328jet\blender\tools\ck\_cr_clip.json", 'w'))
result = R
