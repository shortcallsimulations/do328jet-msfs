# DO328JET - glareshield / windshield junction pass v1 (2026-10-17).  REVIEW tool like radio855_v1.py: builds copies (prefix PFX,
# collection CKREV_GSWin, hidden after the build) - the model is not changed; APPLY=True swaps the new meshes into the model objects (old
# meshes kept as <mesh>_pre_gw1 with a fake user) and adds the new windshield-base beads.  Node names, props, clips, materials unchanged.
# the author: "Go ahead and keep working on the cockpit geometry especially where the glare shield meets the window"; earlier on the v6 sheet
# (LH close-up): "I think you're building the circled shadow into the mesh" (the black edge reads ~1.5 cm in the photo, ours 2.5 cm).
# Photos (reference only - blue front, UHQ, LH phone close-up, through their solved cameras; pixel profiles in the blue view):
#   - outboard of the navy wedge's rounded tip (|BL| ~0.645) there is no black rail: the light end piece runs up to the windshield base,
#     which shows only a thin dark line (seal) on to the A-post;
#   - over the wedge the black band reads 23-25 px where ours reads 27-33, the navy 32-48 px where ours reads 40-57 - the whole wedge
#     is ~20 % too tall about its top edge.
# Changes:
#   1  CKPT_Glareshield rings (11 points: k0 face bottom, k1..k8 lip, k9 / k10 at the windshield base), both sides:
#      a  wedge |BL| WEDGE0..TIP0: k0..k7 heights x WEDGE_S about the top edge k8 (black lip and navy face both ~20 % lower), blended in
#         over WEDGE0 -> WEDGE1;
#      b  outboard of the tip the whole section shrinks to its centroid over TIP0 -> TIP1 (rounded end of the wedge); the faces of the
#         fully shrunk rings are deleted;
#   2  CKPT_GSBead_L / _R (the bead along the wedge's bottom edge, round the tip): same height mapping as 1a so it stays on the edge;
#   3  new CKPT_WSBead_L / _R: black rounded bead in the corner where the end piece meets the windshield, from under the wedge tip to
#      the A-post (photos: ~1 cm dark line along the windshield base; it also covers the end piece / reveal / seal junction the rail used
#      to hide): quarter-ellipse profile BEAD_UP up the glass x BEAD_OUT out into the cockpit, BEAD_DN tucked below the junction.
# exec() with optional PFX, APPLY.
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
PFX = globals().get('PFX', 'SW1_'); APPLY = globals().get('APPLY', False)
WEDGE0, WEDGE1, WEDGE_S = 0.47, 0.53, 0.80
TIP0, TIP1, TIP_KEEP = 0.648, 0.676, 0.04
SEAL_X0, SEAL_X1, SEAL_N = 0.630, 0.812, 30
BEAD_UP, BEAD_OUT, BEAD_DN, BEAD_OFF, BEAD_K = 0.010, 0.016, 0.006, 0.0008, 10
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
coll = bpy.data.collections.get('CKREV_GSWin') or bpy.data.collections.new('CKREV_GSWin')
if coll.name not in [c.name for c in sc.collection.children]: sc.collection.children.link(coll)
RV = {'made': [], 'notes': []}
if APPLY and bpy.data.objects['CKPT_Glareshield'].get('gw1_applied'):
    raise RuntimeError('glareshield junction pass already applied (%s)' % bpy.data.objects['CKPT_Glareshield']['gw1_applied'])

def fresh(nm):
    o = bpy.data.objects.get(nm)
    if o is not None:
        me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0: bpy.data.meshes.remove(me)
def copy_obj(name):
    src = bpy.data.objects[name]; nm = PFX + name; fresh(nm)
    c = src.copy(); c.data = src.data.copy(); c.data.name = nm; c.name = nm
    coll.objects.link(c); c['review_of'] = name; RV['made'].append(nm); return c
def sstep(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

# ------------------------------------------------------------------ 1  CKPT_Glareshield
gs = copy_obj('CKPT_Glareshield'); me = gs.data; NK = 11
Mw = gs.matrix_world; Mi = Mw.inverted()
nring = len(me.vertices) // NK
assert nring * NK == len(me.vertices), 'unexpected glareshield vertex count'
P = [Mw @ v.co for v in me.vertices]
K8 = []                                                # (|x|, z of k8, wedge factor) per ring for the bead mapping
dead = set(); n_w = n_t = 0
for r in range(nring):
    k = [P[r * NK + i].copy() for i in range(NK)]
    ax = abs(k[9].x)
    w_t = sstep((ax - TIP0) / (TIP1 - TIP0))
    w_w = sstep((ax - WEDGE0) / (WEDGE1 - WEDGE0))
    s = 1.0 - (1.0 - WEDGE_S) * w_w
    K8.append((k[9].x, k[8].z, s))
    if w_w > 0:
        ztop = k[8].z
        for i in range(0, 8): k[i].z = ztop - (ztop - k[i].z) * s
        n_w += 1
    if w_t > 0:
        A = sum(k[:9], Vector()) / 9.0; f = 1.0 - (1.0 - TIP_KEEP) * w_t
        for i in range(NK): k[i] = A + (k[i] - A) * f
        n_t += 1
        if w_t >= 0.999: dead.add(r)
    for i in range(NK): me.vertices[r * NK + i].co = Mi @ k[i]
bm = bmesh.new(); bm.from_mesh(me)
# faces lying only on fully shrunk rings (the faces from the last live ring to the first shrunk ring stay = a ~1 mm end cap)
kill = [f for f in bm.faces if {v.index // NK for v in f.verts} <= dead]
bmesh.ops.delete(bm, geom=kill, context='FACES')
loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
bm.to_mesh(me); bm.free(); me.update()
gs['detail'] = (str(gs.get('detail', '')) + ' | gw_v1 (2026-10-17, the author: where the glareshield meets the window): wedge 20 %% lower about its top edge '
                '(black ~2.5 -> 2.0 cm, navy likewise; blue-photo profiles); outboard of the navy tip (|BL| %.3f) the rail ends in a rounded taper (no black '
                'rail to the A-post - photos: light end piece up to a thin dark line, now the rounded bead CKPT_WSBead_<s>)' % TIP0)
RV['notes'].append('CKPT_Glareshield: %d rings wedge lowered, %d rings tapered, %d faces / %d verts removed' % (n_w, n_t, len(kill), len(loose)))

def zmap(x, z):
    """the ring height mapping at |x| (interpolated between rings): z -> k8z - (k8z - z) * s"""
    side = [t for t in K8 if t[0] * x > 0] or K8
    ring = sorted(side, key=lambda t: abs(t[0] - x))[:2]
    (x0, z0, s0), (x1, z1, s1) = ring
    t = 0.0 if abs(x1 - x0) < 1e-6 else max(0.0, min(1.0, (x - x0) / (x1 - x0)))
    ztop = z0 + (z1 - z0) * t; s = s0 + (s1 - s0) * t
    return ztop - (ztop - z) * s if z < ztop else z

# ------------------------------------------------------------------ 2  beads
for S in ('L', 'R'):
    nm = 'CKPT_GSBead_' + S
    if nm not in bpy.data.objects: continue
    b = copy_obj(nm); Mb = b.matrix_world; Mbi = Mb.inverted()
    for v in b.data.vertices:
        p = Mb @ v.co; p.z = zmap(p.x, p.z); v.co = Mbi @ p
    b.data.update(); RV['notes'].append('%s: following the lowered wedge edge' % nm)

# ------------------------------------------------------------------ 3  windshield-base beads
glass = bpy.data.objects['GLASS_Cockpit']; ev = glass.evaluated_get(dg); gme = ev.to_mesh(); gm = glass.matrix_world
gbvh = BVHTree.FromPolygons([gm @ v.co for v in gme.vertices], [list(p.vertices) for p in gme.polygons]); ev.to_mesh_clear()
for S, sg in (('L', 1.0), ('R', -1.0)):
    end = bpy.data.objects.get('CKPT_GSEnd_' + S)
    if end is None: continue
    eme = end.data; Me = end.matrix_world
    EV = [Me @ v.co for v in eme.vertices]
    cols = []
    for j in range(SEAL_N):
        x = sg * (SEAL_X0 + (SEAL_X1 - SEAL_X0) * j / (SEAL_N - 1))
        # junction: the highest end-piece vertex within 6 mm of the glass near this BL
        near = [p for p in EV if abs(p.x - x) < 0.006]
        best = None
        for p in near:
            loc, nrm, idx, dist = gbvh.find_nearest(p)
            if loc is not None and dist < 0.006 and (best is None or p.z > best[0].z): best = (p, loc, nrm)
        if best is None:                                  # fall back to the glareshield's windshield-base point (k9)
            r = min(range(nring), key=lambda q: abs(P[q * NK + 9].x - x)); p = P[r * NK + 9]
            loc, nrm, idx, dist = gbvh.find_nearest(p); best = (p, loc, nrm)
        p, g, n = best
        cab = Vector((x, 3.9, 3.0))
        if n.dot(cab - g) < 0: n = -n                    # normal towards the cockpit
        up = Vector((0, 0, 1)); t = (up - n * up.dot(n)).normalized()
        gz = g + t * ((p.z - g.z) / max(0.2, t.z))       # junction height on the glass surface
        # quarter-ellipse bead in the (t up the glass, n into the cockpit) plane, closed below the junction
        # loop: (-DN, 0) on the glass below the junction -> (UP, 0) bead top on the glass -> quarter ellipse -> (-0.002, OUT) -> (-DN, OUT)
        prof = [(-BEAD_DN, 0.0)] + [(-0.002 + (BEAD_UP + 0.002) * math.cos(a), BEAD_OUT * math.sin(a)) for a in
                                   [math.pi / 2 * i / (BEAD_K - 1) for i in range(BEAD_K)]] + [(-BEAD_DN, BEAD_OUT)]
        cols.append([gz + n * (BEAD_OFF + pn) + t * pt for pt, pn in prof])
    nm = PFX + 'CKPT_WSBead_' + S; fresh(nm)
    sm = bpy.data.meshes.new(nm); NP = len(cols[0]); V = [c for col in cols for c in col]; F = []
    for j in range(len(cols) - 1):
        a0 = j * NP; b0 = (j + 1) * NP
        for i in range(NP):
            i2 = (i + 1) % NP; F.append([a0 + i, a0 + i2, b0 + i2, b0 + i])
    F.append(list(range(NP))[::-1]); F.append([(len(cols) - 1) * NP + i for i in range(NP)])
    sm.from_pydata([tuple(v) for v in V], [], F); sm.materials.append(bpy.data.materials.get('M_GS_Top')); sm.update()
    bm2 = bmesh.new(); bm2.from_mesh(sm); bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces[:]); bm2.to_mesh(sm); bm2.free()
    for poly in sm.polygons: poly.use_smooth = True
    sm.update()
    ob = bpy.data.objects.new(nm, sm); coll.objects.link(ob)
    ob['review_of'] = 'CKPT_WSBead_' + S; ob['target_coll'] = 'INT_Glareshield'
    ob['detail'] = ('Windshield-base bead %s (gw_v1, 2026-10-17): black rounded bead in the corner where the glareshield end piece meets the windshield, '
                    'from under the navy wedge tip to the A-post (photos: ~1 cm dark line along the windshield base), %d mm up the glass x %d mm into the '
                    'cockpit' % (S, BEAD_UP * 1000, BEAD_OUT * 1000))
    RV['made'].append(nm); RV['notes'].append('%s: %d columns, junction z %.3f..%.3f' % (nm, len(cols), min(c[0].z for c in cols), max(c[0].z for c in cols)))

# ------------------------------------------------------------------ apply / park
if APPLY:
    made = [bpy.data.objects[n] for n in RV['made']]
    for c in made:
        tgt = c['review_of']; o = bpy.data.objects.get(tgt)
        if o is None:                                     # new part
            for cl in list(c.users_collection): cl.objects.unlink(c)
            bpy.data.collections[c.get('target_coll', 'INT_Cockpit')].objects.link(c)
            c.name = tgt; c.data.name = tgt; del c['review_of']
            if 'target_coll' in c.keys(): del c['target_coll']
            c.hide_render = False; c.hide_viewport = False
            continue
        old = o.data; keep = old.name; old.name = keep + '_pre_gw1'; old.use_fake_user = True
        o.data = c.data; o.data.name = keep
        if 'detail' in c.keys(): o['detail'] = c['detail']
        bpy.data.objects.remove(c, do_unlink=True)
    if not coll.objects: bpy.data.collections.remove(coll)
    bpy.data.objects['CKPT_Glareshield']['gw1_applied'] = 'v1 wedge x%.2f, taper %.3f-%.3f, WSBead beads' % (WEDGE_S, TIP0, TIP1)
    RV['applied'] = True
else:
    for n in RV['made']:
        o = bpy.data.objects[n]; o.hide_render = True; o.hide_viewport = True
result = RV
