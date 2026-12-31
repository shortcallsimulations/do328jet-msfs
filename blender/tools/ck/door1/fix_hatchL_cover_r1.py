"""DO328JET LH over-wing exit handle cover text - hatchL r1 (2026-10-29 night, cabin pano audit; built for review, NOT deployed).
pano19 (aft node, 'left' face): the LH Type III hatch's handle cover carries REMOVE COVER AND PULL HANDLE / DECKEL ENTFERNEN UND GRIFF
ZIEHEN, like the RH exit (cpm5 HATCH_TypeIII_R_CoverText, from the author's photo p64).  Ours: the LH trim has the cover + red bar, no text.
HATCH_TypeIII_L_Trim is the RH trim turned 180 deg about z through STA 8.706 (vertex match max 2.1 mm, mean 0.6 mm), so the RH text is
copied with the same turn (as cab5 CAB_ExitTrimL) onto the LH cover, child of HATCH_TypeIII_L_Trim; lifted along the cover normal if any
vertex would sit closer than 0.6 mm to (or inside) the LH trim.
Usage: blender -b <in.blend> --factory-startup --python fix_hatchL_cover_r1.py -- <check|save> [out.blend] <report.json>
"""
import bpy, sys, json, math, hashlib
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update()
R = {'mode': MODE, 'warn': []}
YC = 8.706
M = Matrix.Translation(Vector((0, YC, 0))) @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Translation(Vector((0, -YC, 0)))
src = D.objects['HATCH_TypeIII_R_CoverText']; lt = D.objects['HATCH_TypeIII_L_Trim']
if 'HATCH_TypeIII_L_CoverText' in D.objects: raise RuntimeError('LH cover text exists already')
dg = bpy.context.evaluated_depsgraph_get()
def tree_of(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); W = o.matrix_world
    t = BVHTree.FromPolygons([W @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
me = src.data.copy(); me.name = 'HATCH_TypeIII_L_CoverText'; me.transform(M @ src.matrix_world)
TL = tree_of(lt)
def sd(p):
    q, n, i, d = TL.find_nearest(p); return (p - q).dot(n), n
S = [sd(v.co) for v in me.vertices]
dmin = min(s for s, n in S); dmax = max(s for s, n in S)
nav = sum((n for s, n in S), Vector()).normalized()
R['signed_dist_mm_before'] = (round(dmin * 1000, 2), round(dmax * 1000, 2))
if dmin < 0.0006:
    lift = 0.0006 - dmin; me.transform(Matrix.Translation(nav * lift)); R['lift_mm'] = round(lift * 1000, 2)
S2 = [sd(v.co)[0] for v in me.vertices]; R['signed_dist_mm_after'] = (round(min(S2) * 1000, 2), round(max(S2) * 1000, 2))
o = D.objects.new('HATCH_TypeIII_L_CoverText', me)
for c in lt.users_collection: c.objects.link(o)
o.parent = lt; o.matrix_parent_inverse = lt.matrix_world.inverted()
for k in src.keys():
    if not k.startswith('_'): o[k] = src[k]
o['detail'] = 'REMOVE COVER AND PULL HANDLE on the LH exit handle cover (pano19; RH cpm5 text turned 180 deg about z through STA 8.706); child of the hatch trim'
o['tag'] = 'hatchL r1'
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
P = [o.matrix_world @ v.co for v in me.vertices]
R['bbox'] = ([round(min(p[i] for p in P), 4) for i in range(3)], [round(max(p[i] for p in P), 4) for i in range(3)])
# overlaps with the hatch parts at rest and over the hatch clip
res = {}
for fr in (0, 20, 40, 60, 80):
    sc.frame_set(fr); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
    to = tree_of(o); hits = {}
    for n in ('HATCH_TypeIII_L', 'HATCH_TypeIII_L_Trim', 'HATCH_TypeIII_L_ExtBar', 'HATCH_TypeIII_L_ExtHandle', 'CAB_ExitTrimL', 'CAB_Liner'):
        if n in D.objects:
            k = len(to.overlap(tree_of(D.objects[n])))
            if k: hits[n] = k
    res[fr] = hits
R['overlaps'] = res
sc.frame_set(0); vl.update()
R['faces'] = len(me.polygons); R['materials'] = [m.name for m in me.materials]
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
