# DO328JET v1.23 step 2 - pedestal hatch clipping (the author 2026-10-25: "clipping near hatches in center pedestal").
# CKPT_PED_TQHump still carries its old front trough (y 3.401-3.437: a 3.2 mm-pitch floor at z ~2.396, a front wall at y ~3.408
# running down to z 2.386, a cross plate at y ~3.423 standing 12 mm up out of the V valley, side walls at x +-0.177 poking ~8 mm above
# the pedestal).  The v3 pedestal (V valley + the two 24 mm cover recesses) buried most of it, but in the recesses it stands up through
# the test / ENG MAINT panels and through the lower end of both closed covers (cover x hump 39 triangle pairs, panel x hump 12 each),
# and the side-wall stubs show at the pedestal edges.  The hump top itself starts at y 3.440 on the pedestal crest and is untouched.
# Fix: delete the hump faces lying wholly forward of y 3.4370 (48 faces; the pedestal surface is under all of them).
# Run in background Blender:  blender -b <in.blend> --factory-startup --python _v123_ped.py -- <report.json> [<out.blend>]
import bpy, bmesh, json, sys, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

Y_CUT = 3.4370
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
REPORT = argv[0] if argv else None
OUT = argv[1] if len(argv) > 1 else None
D = bpy.data
rep = {}


def bvh(o, M=None):
    M = M or o.matrix_world
    return BVHTree.FromPolygons([M @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])


def cover_M(C, deg):
    base = C.matrix_basis
    Rm = Matrix.Translation(base.to_translation()) @ Matrix.Rotation(math.radians(deg), 4, 'X') @ Matrix.Diagonal(base.to_scale().to_4d())
    return C.parent.matrix_world @ C.matrix_parent_inverse @ Rm


def overlaps():
    r = {}
    Hb = bvh(D.objects['CKPT_PED_TQHump'])
    for s in ('L', 'R'):
        C = D.objects['CKPT_PED_COVER_' + s]; T = C.parent
        r['cover_%s_x_hump' % s] = len(bvh(C).overlap(Hb))
        r['panel_%s_x_hump' % s] = len(bvh(T).overlap(Hb))
        r['cover_%s_sweep_hump_deg' % s] = [d for d in range(0, -101, -5) if bvh(C, cover_M(C, d)).overlap(Hb)]
    return r


H = D.objects['CKPT_PED_TQHump']; me = H.data; mw = H.matrix_world
rep['before'] = overlaps()
rep['faces_before'] = len(me.polygons); rep['users'] = me.users
rep['custom_normals'] = bool(getattr(me, 'has_custom_normals', False))
bm = bmesh.new(); bm.from_mesh(me)
kill = [f for f in bm.faces if max((mw @ v.co).y for v in f.verts) < Y_CUT]
rep['deleted_faces'] = len(kill)
bmesh.ops.delete(bm, geom=kill, context='FACES')
bm.to_mesh(me); bm.free(); me.update()
rep['faces_after'] = len(me.polygons)
ys = [(mw @ v.co).y for v in me.vertices]
rep['min_y_after'] = round(min(ys), 4)
rep['verts_fwd_of_cut'] = sum(1 for y in ys if y < Y_CUT)
rep['after'] = overlaps()
# anything of the hump left standing above the pedestal forward of the hump top (rays straight down onto the pedestal)
P = D.objects['CKPT_Pedestal']; Pb = bvh(P); above = []
for v in me.vertices:
    p = mw @ v.co
    if p.y < 3.4425:
        hit = Pb.ray_cast(p + Vector((0, 0, 0.05)), Vector((0, 0, -1)), 0.2)
        if hit[0] is not None and p.z - hit[0].z > 0.0005: above.append([round(p.x, 4), round(p.y, 4), round((p.z - hit[0].z) * 1000, 2)])
rep['hump_verts_above_pedestal_fwd_of_3.4425'] = above[:20]
if REPORT:
    json.dump(rep, open(REPORT, 'w'), indent=1)
if OUT:
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
print('V123PED', json.dumps({k: rep[k] for k in ('deleted_faces', 'faces_after', 'min_y_after')}))
