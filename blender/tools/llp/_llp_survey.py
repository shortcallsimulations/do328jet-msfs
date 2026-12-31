# Landing-light AO patch survey (2026-10-21, READ-ONLY, background on main, nothing saved).
# FUS_Fuselage faces in the belly-fairing zone round the landing lights: per corner + centre, cast outward (radial about WL 2.5): hit the
# belly fairing (B), a landing-light part (L) or nothing (-).  Also: UV of each face, the r5 hidden-pack faces nearby, UV occupancy
# of the whole FUSELAGE set at 1024 (to find free space).  -> <out>.json, <out>_occ.npy
#   usage: blender -b <main.blend> --python _llp_survey.py -- <out_prefix>
import bpy, bmesh, sys, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--') + 1]
D = bpy.data; bpy.context.scene.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
def bvh(names):
    bm = bmesh.new()
    for n in names:
        o = D.objects.get(n)
        if o is None: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); t = bmesh.new(); t.from_mesh(me); oe.to_mesh_clear(); t.transform(o.matrix_world)
        vs = [bm.verts.new(v.co) for v in t.verts]
        for f in t.faces:
            try: bm.faces.new([vs[v.index] for v in f.verts])
            except ValueError: pass
        t.free()
    tr = BVHTree.FromBMesh(bm); bm.free(); return tr
LAMP = [o.name for o in D.objects if o.name.startswith('LIGHT_Landing')]
TB = bvh(['FUS_BellyQuad']); TL = bvh(LAMP)
o = D.objects['FUS_Fuselage']; me = o.data; M = o.matrix_world; uvl = me.uv_layers['UV_TEX'].data
co = np.array([tuple(M @ v.co) for v in me.vertices])
R = {'lamp_objs': LAMP, 'faces': []}
for f in me.polygons:
    c = M @ f.center
    if not (7.9 < c.y < 9.7 and abs(c.x) > 0.45 and c.z < 2.05): continue
    hits = ''
    for p in [Vector(co[v]) for v in f.vertices] + [c]:
        n = Vector((p.x, 0, p.z - 2.5)).normalized()
        hb = TB.ray_cast(p + n * 0.001, n, 0.6); hl = TL.ray_cast(p + n * 0.001, n, 0.6)
        dB = (hb[0] - p).length if hb[0] is not None else 9; dL = (hl[0] - p).length if hl[0] is not None else 9
        hits += '-' if min(dB, dL) > 8 else ('L' if dL < dB else 'B')
    u = np.array([tuple(uvl[li].uv) for li in f.loop_indices])
    R['faces'].append({'i': f.index, 'c': [round(c.x, 4), round(c.y, 4), round(c.z, 4)], 'hits': hits, 'uv': u.round(5).tolist()})
# UV occupancy of the whole set (1024) + where the skin's hidden pack is (faces fully under the belly fairing, all corners 'B')
SET = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects']
N = 1024; occ = np.zeros((N, N), np.uint8)
for n in SET:
    ob = D.objects.get(n)
    if ob is None or ob.type != 'MESH' or ob.data.uv_layers.get('UV_TEX') is None: continue
    m2 = ob.data; uv2 = np.empty(len(m2.loops) * 2); m2.uv_layers['UV_TEX'].data.foreach_get('uv', uv2); uv2 = uv2.reshape(-1, 2)
    m2.calc_loop_triangles(); tl = np.empty(len(m2.loop_triangles) * 3, np.int64); m2.loop_triangles.foreach_get('loops', tl); T = uv2[tl.reshape(-1, 3)]
    for tri in T:                                            # coarse: mark the bbox texels of each triangle (conservative)
        x0, x1 = int(tri[:, 0].min() * N), int(np.ceil(tri[:, 0].max() * N)); y0, y1 = int((1 - tri[:, 1].max()) * N), int(np.ceil((1 - tri[:, 1].min()) * N))
        occ[max(y0, 0):min(y1, N), max(x0, 0):min(x1, N)] = 255
np.save(OUT + '_occ.npy', occ)
json.dump(R, open(OUT + '.json', 'w'))
print('LLP_SURVEY_DONE', len(R['faces']))
