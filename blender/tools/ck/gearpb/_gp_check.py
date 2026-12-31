# background check of the gp patch: lever (UP / mid / DN) vs the gear panel body and the main panel; mesh hygiene.  Never saves.
import bpy, bmesh, sys, json, math
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
A = json.loads(open(sys.argv[sys.argv.index('--')+1], encoding='utf-8').read()); out = {}
g = {'__name__': '__gp_check__', 'ARGS': {}}; exec(compile(open(A['patch'], encoding='utf-8').read(), A['patch'], 'exec'), g); out['patch'] = g.get('RESULT')
def bvh(o, M=None):
    M = M or o.matrix_world; me = o.data
    return BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]), me
body = bpy.data.objects['CKPT_GearPanel']; lev = bpy.data.objects['CKPT_GearLever']; pan = bpy.data.objects['CKPT_Panel']
Bb, meb = bvh(body); Bp, mep = bvh(pan)
M0 = lev.matrix_world.copy()
res = {}
for deg in (0.0, -10.0, -21.0, -32.0, -42.0):
    M = M0 @ Matrix.Rotation(math.radians(deg), 4, 'X'); Bl, mel = bvh(lev, M)
    pairs = Bl.overlap(Bb); mats = {}
    for i, j in pairs:
        k = '%s|%s' % (mel.materials[mel.polygons[i].material_index].name, meb.materials[meb.polygons[j].material_index].name); mats[k] = mats.get(k, 0)+1
    pp = Bl.overlap(Bp); res[str(deg)] = {'body': mats, 'panel': len(pp)}
out['lever_overlaps'] = res
for o in (body, lev):
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    out[o.name] = dict(verts=len(me.vertices), faces=len(me.polygons), tris=sum(len(p.vertices)-2 for p in me.polygons), zero=sum(1 for p in me.polygons if p.area < 1e-11),
                       loose=sum(1 for v in bm.verts if not v.link_faces), nonmanifold_edges=sum(1 for e in bm.edges if not e.is_manifold),
                       mats=[m.name for m in me.materials])
    bm.free()
out['children'] = {c.name: c.parent.name for c in bpy.data.objects if c.parent in (body, lev)}
json.dump(out, open(A['out'], 'w'), indent=1, default=str)
