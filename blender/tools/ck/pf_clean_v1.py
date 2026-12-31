# DO328JET - A-post foot cleanup (review) v1 (2026-10-17): remove the leftover patch faces and the reveal fin at both post feet, round off
# the glareshield rail's square end.  REVIEW tool: copies with prefix SW1_ in collection CKREV_PF (cleared first), hidden after the build;
# APPLY=True swaps the meshes in (old kept as <mesh>_pre_pfc, fake user); guard CKPT_Liner['pfc_applied'].
# Survey: the lining's cockpit face is a plate parallel to the windshield (normal ~(-/+0.50, 0.58, -0.64)); at the foot the gap to the
# glareshield end is filled with leftover n-gons (6-13 corners) standing sideways (the light shards), the side-window reveal strip runs
# below the lining as a light fin (strip face 6 + six small foot faces 0-5), and the rail's flat end cap shows under the post.
import bpy, bmesh, math
from mathutils import Vector
PFX = 'SW1_'; APPLY = globals().get('APPLY', False)
ZCUT = globals().get('ZCUT', 2.885)              # reveal strip bottom lifted to this WL
RAIL_END = globals().get('RAIL_END', (0.9, 0.7, 0.35))   # last three rail rings shrunk about their centres -> tapered, rounded end
NK = 11
sc = bpy.context.scene
coll = bpy.data.collections.get('CKREV_PF') or bpy.data.collections.new('CKREV_PF')
if coll.name not in [c.name for c in sc.collection.children]: sc.collection.children.link(coll)
for o in list(coll.objects):
    me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0: bpy.data.meshes.remove(me)
RV = {'made': [], 'notes': []}
if APPLY and bpy.data.objects['CKPT_Liner'].get('pfc_applied'): raise RuntimeError('post-foot cleanup already applied')
def copy_obj(name):
    src = bpy.data.objects[name]; nm = PFX + name
    c = src.copy(); c.data = src.data.copy(); c.data.name = nm; c.name = nm
    coll.objects.link(c); c['review_of'] = name; RV['made'].append(nm); return c

# 1  lining: sideways leftover n-gons in the two post-foot boxes
L = copy_obj('CKPT_Liner'); M = L.matrix_world; N3 = M.to_3x3()
bm = bmesh.new(); bm.from_mesh(L.data); bm.faces.ensure_lookup_table()
kill = []
for f in bm.faces:
    c = M @ f.calc_center_median(); sg = 1.0 if c.x > 0 else -1.0
    if not (0.74 < abs(c.x) < 0.86 and 3.49 < c.y < 3.56 and 2.83 < c.z < 2.89): continue
    nref = Vector((-0.5 * sg, 0.58, -0.64)).normalized(); n = (N3 @ f.normal).normalized()
    if len(f.verts) >= 6 and abs(n.dot(nref)) < 0.9: kill.append(f)
bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(L.data); bm.free(); L.data.update()
RV['notes'].append('CKPT_Liner: %d leftover patch faces removed at the post feet' % len(kill))

# 2  side-window reveal strips: foot faces removed, strip bottom lifted to ZCUT
for S in ('L', 'R'):
    rn = 'CKPT_Reveal_SideWin_' + S
    if rn not in bpy.data.objects: continue
    c = copy_obj(rn); Mr = c.matrix_world; Mri = Mr.inverted()
    bm = bmesh.new(); bm.from_mesh(c.data); bm.faces.ensure_lookup_table()
    # the post strip = the face with the longest vertical extent whose bottom is at the post foot
    def ext(f): zs = [(Mr @ v.co).z for v in f.verts]; return max(zs) - min(zs), min(zs)
    strip = max((f for f in bm.faces if ext(f)[1] < 2.90 and 0.6 < abs((Mr @ f.calc_center_median()).x) < 0.9), key=lambda f: ext(f)[0])
    vs = sorted(strip.verts, key=lambda v: (Mr @ v.co).z); lo2, hi2 = vs[:2], vs[2:]
    for v in lo2:
        p = Mr @ v.co; q = Mr @ min(hi2, key=lambda h: ((Mr @ h.co) - p).length).co
        if q.z > p.z and p.z < ZCUT: v.co = Mri @ (p + (q - p) * ((ZCUT - p.z) / (q.z - p.z)))
    foot = [f for f in bm.faces if f is not strip and max((Mr @ v.co).z for v in f.verts) < ZCUT + 0.01 and abs((Mr @ f.calc_center_median()).y - 3.53) < 0.03]
    bmesh.ops.delete(bm, geom=foot, context='FACES'); bm.to_mesh(c.data); bm.free(); c.data.update()
    RV['notes'].append('%s: post strip bottom lifted to WL %.3f, %d foot faces removed' % (rn, ZCUT, len(foot)))

# 3  rail end: last ring each side shrunk about its centre -> rounded end instead of the flat cap
G = copy_obj('CKPT_Glareshield'); Mg = G.matrix_world; Mgi = Mg.inverted(); me = G.data
nring = len(me.vertices) // NK
for k, fac in enumerate(RAIL_END):                 # rings 2,1,0 from each end: k=0 -> third from the end
    for r in (2 - k, nring - 3 + k):
        pts = [Mg @ me.vertices[r * NK + i].co for i in range(NK)]
        ctr = sum(pts, Vector()) / NK
        for i, p in enumerate(pts): me.vertices[r * NK + i].co = Mgi @ (ctr + (p - ctr) * fac)
me.update(); RV['notes'].append('CKPT_Glareshield: last three rings each end shrunk %s (tapered, rounded rail ends)' % (RAIL_END,))

if APPLY:
    for n in list(RV['made']):
        c = bpy.data.objects[n]; o = bpy.data.objects[c['review_of']]
        old = o.data; keep = old.name; old.name = keep + '_pre_pfc'; old.use_fake_user = True
        o.data = c.data; o.data.name = keep; bpy.data.objects.remove(c, do_unlink=True)
    if not coll.objects: bpy.data.collections.remove(coll)
    bpy.data.objects['CKPT_Liner']['pfc_applied'] = 'v1 zcut %.3f rail end %s' % (ZCUT, RAIL_END)
    RV['applied'] = True
else:
    for n in RV['made']:
        o = bpy.data.objects[n]; o.hide_render = True; o.hide_viewport = True
result = RV
