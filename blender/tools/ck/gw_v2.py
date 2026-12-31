# DO328JET - glareshield / windshield junction pass v2 (2026-10-17).  REVIEW tool (as gw_v1.py / radio855_v1.py): builds copies with prefix
# PFX in collection CKREV_GSWin (cleared first - the v1 copies go), hidden after the build; the model is not changed.  APPLY=True swaps the
# new meshes into the model objects (old meshes kept as <mesh>_pre_gw2 with a fake user) and adds the new frame strips.
# the author: "Go ahead and keep working on the cockpit geometry especially where the glare shield meets the window".
# v1 (taper the rail outboard of the navy tip to a point + round bead on the glass) looked wrong from the pilot's seat: two spikes meeting
# at the tip, a hose-like bead, light slivers poking through.  The surface survey (ray stacks every 5 mm of BL) showed why the junction
# has always been ragged: the rail's front edge (k9) stops ~5 mm below / aft of the windshield's bottom edge, and in that gap the seal,
# reveal, A-post liner and end piece all poke up through each other (and the reveal up to 13 mm through the glass).
# v2:
#   1  CKPT_Glareshield: the rail runs on to the A-post as before (no taper).  Wedge height: v1 lowered the wedge 20 % about its top
#      edge; measured again across the whole span in the blue photo (navy runs per pixel column) the navy face height already matches
#      (photo 52-56 px vs model 54-58 px near the tips) and lowering only lifted its bottom edge away from the photo's - so WEDGE_S = 1.0
#      (off; kept as a parameter).  Outboard of the navy tip (|BL| >= X_LIGHT) the photos (blue front 2x zoom, phone close-up) show one straight dark band
#      running on to the A-post at the top and, below it, a light strip, a thin dark line and a mid-grey face before the light end piece -
#      not the model's 2.5 cm solid black rail.  OUT_MAT 'split' (default): there the lower half of the rail's rounded aft lip (faces k2-k5)
#      takes the light end-piece colour, the upper lip and the top stay black (from the pilot's seat the rail still reads black to the
#      post, v5); 'light': whole lip and top light; 'black': unchanged colours.
#   2  CKPT_GSBead_L / _R: same height mapping as 1 (only when WEDGE_S < 1), so the wedge outline stays on the edge.
#   3  new CKPT_WSFrame_L / _R: black windshield frame strip lying on the glass along its bottom edge, |BL| FR_X0 -> 0.81 (into the
#      A-post): from just below the glass edge L_UP up the glass, TH thick, rounded top edge.  The rail lip hides the glass up to ~3 cm
#      above its bottom edge (pilot's eye ~2.9 cm, blue photo camera ~3.3 cm), so only the top ~1 cm shows - a dark frame line above the
#      glareshield (photos: dark frame band with screws along the windshield base; in the phone close-up: frame band, light strip (the
#      lit top corner of the glareshield), dark band, lighter lip - the order v2 gives).  It also stops the view through the bottom of
#      the glass onto the exterior skin just above the rail.
#   4  seal / reveal / liner / end piece vertices that poke up through the rail top or into the gap (or out through the glass) next to
#      the rail are pushed down 2.5 mm below the rail-top plane: hidden under the rail and the frame strip (no more slivers).
# exec() with optional PFX, APPLY, OUT_MAT, WEDGE_S.
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
PFX = globals().get('PFX', 'SW1_'); APPLY = globals().get('APPLY', False); OUT_MAT = globals().get('OUT_MAT', 'split')
WEDGE0, WEDGE1 = 0.47, 0.53; WEDGE_S = globals().get('WEDGE_S', 1.0)
X_LIGHT = 0.645                      # rail faces with both rings at |BL| >= this get the light end-piece material (OUT_MAT split / light)
FR_X0, FR_X1 = 0.08, 0.12            # frame strip fades in over this |BL| range (inboard of 0.06 the two panes meet in the V)
L_UP, TH, RAD, NR = 0.040, 0.003, 0.0025, 6
CL_X0, CL_X1, CL_LINER_X1 = 0.55, 0.815, 0.75
CL_OBJ = ['CKPT_GSEnd_L', 'CKPT_GSEnd_R', 'CKPT_Liner', 'CKPT_Reveal_Windshield_L', 'CKPT_Reveal_Windshield_R',
          'CKPT_Seal_Windshield_L', 'CKPT_Seal_Windshield_R']
CAB = Vector((0.0, 4.2, 2.6))        # a point inside the cockpit (glass normal sign)
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
coll = bpy.data.collections.get('CKREV_GSWin') or bpy.data.collections.new('CKREV_GSWin')
if coll.name not in [c.name for c in sc.collection.children]: sc.collection.children.link(coll)
for o in list(coll.objects):                                  # earlier review builds (v1 strips / beads) go
    me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0: bpy.data.meshes.remove(me)
RV = {'made': [], 'notes': []}
if APPLY and bpy.data.objects['CKPT_Glareshield'].get('gw2_applied'):
    raise RuntimeError('glareshield junction pass already applied (%s)' % bpy.data.objects['CKPT_Glareshield']['gw2_applied'])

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
def bez(a, k, d, t): return a * (1 - t) ** 2 + k * (2 * t * (1 - t)) + d * (t * t)

# ------------------------------------------------------------------ 1  CKPT_Glareshield
gs = copy_obj('CKPT_Glareshield'); me = gs.data; NK = 11
Mw = gs.matrix_world; Mi = Mw.inverted()
nring = len(me.vertices) // NK
assert nring * NK == len(me.vertices), 'unexpected glareshield vertex count'
P = [Mw @ v.co for v in me.vertices]
RX = [P[r * NK + 9].x for r in range(nring)]
K8 = []; n_w = 0
for r in range(nring):
    k = [P[r * NK + i].copy() for i in range(NK)]
    w_w = sstep((abs(k[9].x) - WEDGE0) / (WEDGE1 - WEDGE0)); s = 1.0 - (1.0 - WEDGE_S) * w_w
    K8.append((k[9].x, k[8].z, s))
    if w_w > 0 and WEDGE_S < 1:
        ztop = k[8].z
        for i in range(0, 8): k[i].z = ztop - (ztop - k[i].z) * s
        n_w += 1
    for i in range(NK): me.vertices[r * NK + i].co = Mi @ k[i]
n_l = 0
if OUT_MAT in ('light', 'split'):
    mats = [m.name if m else '' for m in me.materials]
    i_top, i_lin = mats.index('M_GS_Top'), mats.index('M_CkLiner')
    for p in me.polygons:
        rs = {v // NK for v in p.vertices}; ks = {v % NK for v in p.vertices}
        if p.material_index != i_top or min(abs(RX[r]) for r in rs) < X_LIGHT - 1e-4: continue
        if OUT_MAT == 'light' or min(ks) in (2, 3, 4):        # split: lower half of the aft lip (k2-k5) only
            p.material_index = i_lin; n_l += 1
me.update()
gs['detail'] = (str(gs.get('detail', '')) + ' | gw_v2 (2026-10-17, the author: where the glareshield meets the window): %s%s; windshield frame strip CKPT_WSFrame_<s> on the glass along its bottom edge; seal / reveal / liner / end '
                'piece no longer poke through next to the rail' % ('wedge %d %% lower about its top edge; ' % round((1 - WEDGE_S) * 100) if WEDGE_S < 1 else '', {'light': 'rail outboard of the navy tip (|BL| >= %.3f) in the light end-piece colour' % X_LIGHT,
                                                    'split': 'outboard of the navy tip (|BL| >= %.3f) the lower half of the rail lip in the light end-piece '
                                                             'colour, upper lip / top black' % X_LIGHT}.get(OUT_MAT, 'rail black to the A-post')))
RV['notes'].append('CKPT_Glareshield: %d rings wedge lowered, %d faces -> light (%s)' % (n_w, n_l, OUT_MAT))

def zmap(x, z):
    side = [t for t in K8 if t[0] * x > 0] or K8
    (x0, z0, s0), (x1, z1, s1) = sorted(side, key=lambda t: abs(t[0] - x))[:2]
    t = 0.0 if abs(x1 - x0) < 1e-6 else max(0.0, min(1.0, (x - x0) / (x1 - x0)))
    ztop = z0 + (z1 - z0) * t; s = s0 + (s1 - s0) * t
    return ztop - (ztop - z) * s if z < ztop else z

# ------------------------------------------------------------------ 2  wedge outline beads
for S in (('L', 'R') if WEDGE_S < 1 else ()):
    nm = 'CKPT_GSBead_' + S
    if nm not in bpy.data.objects: continue
    b = copy_obj(nm); Mb = b.matrix_world; Mbi = Mb.inverted()
    for v in b.data.vertices:
        p = Mb @ v.co; p.z = zmap(p.x, p.z); v.co = Mbi @ p
    b.data.update(); RV['notes'].append('%s: following the lowered wedge edge' % nm)

# ------------------------------------------------------------------ ring frames at the glass (per side, sorted outboard)
glass = bpy.data.objects['GLASS_Cockpit']; ev = glass.evaluated_get(dg); gme = ev.to_mesh(); gm = glass.matrix_world
gbvh = BVHTree.FromPolygons([gm @ v.co for v in gme.vertices], [list(p.vertices) for p in gme.polygons]); ev.to_mesh_clear()
UP = Vector((0, 0, 1))
def ring_frame(r):
    k8 = P[r * NK + 8]; k9 = P[r * NK + 9]
    loc, n, idx, dist = gbvh.find_nearest(k9)
    n = n.normalized()
    if n.dot(CAB - loc) < 0: n = -n
    tg = (UP - n * UP.dot(n)).normalized()
    tr = (k8 - k9).normalized(); nr = Vector((0.0, -tr.z, tr.y))
    if nr.z < 0: nr = -nr
    return {'x': k9.x, 'k8': k8.copy(), 'k9': k9.copy(), 'g0': loc.copy(), 'n': n, 'tg': tg, 'tr': tr, 'nr': nr, 'gd': dist}
SIDES = {}
for S, sg in (('L', 1.0), ('R', -1.0)):
    rs = sorted([r for r in range(nring) if sg * RX[r] >= min(CL_X0, FR_X0) - 0.02], key=lambda r: abs(RX[r]))
    F = []
    for r in rs:                                              # skip near-duplicate rings (two at |BL| 0.612)
        if F and abs(abs(RX[r]) - abs(F[-1]['x'])) < 0.001: continue
        F.append(ring_frame(r))
    # near the navy tip (|BL| ~0.60-0.61) the nearest glass face to k9 is the pane's edge face, not its inner face (normal ~40 deg off):
    # those rings take the side's mean inner-face normal and a glass point interpolated from the good neighbours
    nref = sum((f['n'] for f in F), Vector()).normalized()
    good = [i for i, f in enumerate(F) if f['n'].dot(nref) > math.cos(math.radians(20))]
    nbad = 0
    for i, f in enumerate(F):
        if i in good: continue
        lo = max([j for j in good if j < i], default=None); hi = min([j for j in good if j > i], default=None)
        if lo is None or hi is None: continue
        t = (abs(f['x']) - abs(F[lo]['x'])) / max(1e-6, abs(F[hi]['x']) - abs(F[lo]['x']))
        f['g0'] = F[lo]['g0'].lerp(F[hi]['g0'], t); f['n'] = F[lo]['n'].lerp(F[hi]['n'], t).normalized()
        f['tg'] = (UP - f['n'] * UP.dot(f['n'])).normalized(); nbad += 1
    # the nearest-point glass base wanders 1-2 mm ring to ring (pane edge vs inner face) - visible as a wavy frame line: fit smooth
    # curves (cubic in |BL| for the base point, quadratic for the normal), dropping points > 2.5 mm off the first fit
    import numpy as np
    A = np.array([abs(f['x']) for f in F]); keep = np.array([i in good for i in range(len(F))])
    Gp = np.array([list(f['g0']) for f in F]); Nn = np.array([list(f['n']) for f in F])
    for it in range(2):
        cg = [np.polyfit(A[keep], Gp[keep, c], 3) for c in range(3)]
        res = np.sqrt(sum((np.polyval(cg[c], A) - Gp[:, c]) ** 2 for c in range(3)))
        keep = keep & (res < 0.0025) if it == 0 else keep
    cn = [np.polyfit(A[keep], Nn[keep, c], 2) for c in range(3)]
    for i, f in enumerate(F):
        f['g0'] = Vector([float(np.polyval(cg[c], A[i])) for c in range(3)])
        f['n'] = Vector([float(np.polyval(cn[c], A[i])) for c in range(3)]).normalized()
        f['tg'] = (UP - f['n'] * UP.dot(f['n'])).normalized()
    SIDES[S] = F
    RV['notes'].append('%s: %d ring frames, %d glass normals repaired, glass base fitted (%d points, max shift %.1f mm)'
                       % (S, len(F), nbad, int(keep.sum()), float(res.max()) * 1000))
RV['notes'].append('glass gap at k9: %.1f .. %.1f mm' % (min(f['gd'] for f in SIDES['L']) * 1000, max(f['gd'] for f in SIDES['L']) * 1000))
def frame_at(x):
    F = SIDES['L' if x > 0 else 'R']; ax = abs(x)
    if ax <= abs(F[0]['x']): return F[0]
    if ax >= abs(F[-1]['x']): return F[-1]
    for a, b in zip(F, F[1:]):
        if abs(a['x']) <= ax <= abs(b['x']):
            t = (ax - abs(a['x'])) / max(1e-6, abs(b['x']) - abs(a['x']))
            o = {}
            for key in ('k8', 'k9', 'g0', 'n', 'tg', 'tr', 'nr'): o[key] = a[key].lerp(b[key], t)
            for key in ('n', 'tg', 'tr', 'nr'): o[key].normalize()
            return o

# ------------------------------------------------------------------ 3  windshield frame strips
mat_fr = bpy.data.materials.get('M_GS_Top')
for S in ('L', 'R'):
    cols = []
    for f in SIDES[S]:
        ax = abs(f['x'])
        if ax < FR_X0 - 1e-4: continue
        w = sstep((ax - FR_X0) / (FR_X1 - FR_X0))
        g0, n, tg = f['g0'], f['n'], f['tg']
        lu = L_UP * w + 0.002; th = TH * w + 0.0008; rd = min(RAD * w + 0.0004, th * 0.9)
        # (u up the glass from its bottom edge, v off the glass into the cockpit); rounded top edge
        uv = [(-0.004, -0.0005), (-0.004, th)] + [(lu - rd + rd * math.sin(a), th - rd + rd * math.cos(a)) for a in
                                                  [math.pi / 2 * i / (NR - 1) for i in range(NR)]] + [(lu, -0.0005)]
        cols.append([g0 + tg * u + n * v for u, v in uv])
    nm = PFX + 'CKPT_WSFrame_' + S; fresh(nm)
    sm = bpy.data.meshes.new(nm); NP = len(cols[0]); V = [c for col in cols for c in col]; F = []; SM = []
    for j in range(len(cols) - 1):
        a0 = j * NP; b0 = (j + 1) * NP
        for i in range(NP):
            i2 = (i + 1) % NP; F.append([a0 + i, a0 + i2, b0 + i2, b0 + i]); SM.append(2 <= i < NP - 2)
    F.append(list(range(NP))[::-1]); SM.append(False); F.append([(len(cols) - 1) * NP + i for i in range(NP)]); SM.append(False)
    sm.from_pydata([tuple(v) for v in V], [], F); sm.materials.append(mat_fr)
    for poly, s_ in zip(sm.polygons, SM): poly.use_smooth = s_
    bm2 = bmesh.new(); bm2.from_mesh(sm); bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces[:]); bm2.to_mesh(sm); bm2.free(); sm.update()
    ob = bpy.data.objects.new(nm, sm); coll.objects.link(ob)
    ob['review_of'] = 'CKPT_WSFrame_' + S; ob['target_coll'] = 'INT_Cockpit'
    ob['detail'] = ('Windshield frame strip %s (gw_v2, 2026-10-17): black strip on the glass along the windshield bottom edge, %d mm up the glass, '
                    '%d mm thick, |BL| %.2f -> A-post; the glareshield rail hides its lower part, the top shows as the dark frame line above the '
                    'glareshield (photos)' % (S, L_UP * 1000, TH * 1000, FR_X0))
    RV['made'].append(nm); RV['notes'].append('%s: %d columns' % (nm, len(cols)))

# ------------------------------------------------------------------ 4  push what pokes through next to the rail under it
for name in CL_OBJ:
    if name not in bpy.data.objects: continue
    o = bpy.data.objects[name]; Mo = o.matrix_world; Moi = Mo.inverted()
    x1 = CL_LINER_X1 if name == 'CKPT_Liner' else CL_X1
    hits = []
    for v in o.data.vertices:
        p = Mo @ v.co
        if not (CL_X0 <= abs(p.x) <= x1) or not (3.20 < p.y < 3.55) or not (2.78 < p.z < 2.95): continue
        f = frame_at(p.x)
        L = (f['k8'] - f['k9']).length
        s = (p - f['k9']).dot(f['tr']); h_r = (p - f['k9']).dot(f['nr']); h_g = (p - f['g0']).dot(f['n'])
        if -0.015 <= s <= L + 0.004 and -0.0025 < h_r < 0.03 and h_g > -0.03:
            hits.append((v.index, Moi @ (p - f['nr'] * (h_r + 0.0025))))
    if not hits: RV['notes'].append('%s: nothing poking through' % name); continue
    c = copy_obj(name)
    for i, co in hits: c.data.vertices[i].co = co
    c.data.update(); RV['notes'].append('%s: %d vertices pushed under the rail top' % (name, len(hits)))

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
        old = o.data; keep = old.name; old.name = keep + '_pre_gw2'; old.use_fake_user = True
        o.data = c.data; o.data.name = keep
        if 'detail' in c.keys(): o['detail'] = c['detail']
        bpy.data.objects.remove(c, do_unlink=True)
    if not coll.objects: bpy.data.collections.remove(coll)
    bpy.data.objects['CKPT_Glareshield']['gw2_applied'] = 'v2 wedge x%.2f, outboard %s, WSFrame strips %d mm, junction cleaned' % (WEDGE_S, OUT_MAT, L_UP * 1000)
    RV['applied'] = True
else:
    for n in RV['made']:
        o = bpy.data.objects[n]; o.hide_render = True; o.hide_viewport = True
result = RV
