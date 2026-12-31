# DO328JET - glareshield navy face flat to the tips, v1 (2026-10-17).  REVIEW tool (as gw_v2.py): copies with prefix PFX in collection
# CKREV_GSFace (cleared first), hidden after the build; the model is not changed.  APPLY=True swaps the new meshes into the model objects
# (old meshes kept as <mesh>_pre_gsflat with a fake user).  Guard: CKPT_Glareshield['gsflat_applied'].
# the author (on the v0.79 junction sheets): 'is there a bend in the actual panel that the autopilot chrono and warning lights sit on? That
# should be perfectly flat on the front the whole way'.
# Survey (CKPT_Glareshield rings, 11 points, k0 = navy face bottom, k1 = navy face top): from the centre to |BL| 0.47 the navy face is one
# plane (k0 y 3.3787 z 2.8435, leaning back 15.1 deg; FGP, chronos, MASTER WARN / CAUT, GS CNCL all sit on it).  Between |BL| 0.47 and
# 0.53 it kinks: the outboard wedge (to the rounded tip at 0.645) stands vertical and 4-5.4 cm further aft (toward the pilot) - the bend.
# Changes (both sides):
#   1  CKPT_Glareshield rings 0.47 < |BL| <= 0.645: k0 and k1 moved (in y only - the face outline seen from the front is unchanged) onto
#      the centre plane, so the navy face is one flat plane from the centre to the tips; the underside of the black lip above it (k1-k2)
#      becomes an overhang like the centre one (10.7 cm at 0.44 tapering to 4.3 cm at the tip).
#   2  CKPT_GSBead_L / _R (black outline along the wedge's bottom edge and round the tip): moved with the face (same y shift, interpolated
#      between rings at the bead's height).
#   3  CKPT_GSEnd_L / _R (90 vertices each) and CKPT_GSEar_L / _R (30 each) that would now poke 0.5-1.5 cm through the face from behind
#      are pushed 2 mm behind the face plane, back inside the glareshield body (the old set-back face used to hide them).
# exec() with optional PFX, APPLY.
import bpy, math
from mathutils import Vector
PFX = globals().get('PFX', 'SW1_'); APPLY = globals().get('APPLY', False)
X0, X1 = 0.47, 0.645                          # |BL| range of the rings that move (0.47 = last ring on the centre plane, 0.645 = tip)
NK = 11
coll = bpy.data.collections.get('CKREV_GSFace') or bpy.data.collections.new('CKREV_GSFace')
sc = bpy.context.scene
if coll.name not in [c.name for c in sc.collection.children]: sc.collection.children.link(coll)
for o in list(coll.objects):
    me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0: bpy.data.meshes.remove(me)
RV = {'made': [], 'notes': []}
if APPLY and bpy.data.objects['CKPT_Glareshield'].get('gsflat_applied'):
    raise RuntimeError('flat-face pass already applied (%s)' % bpy.data.objects['CKPT_Glareshield']['gsflat_applied'])

def fresh(nm):
    o = bpy.data.objects.get(nm)
    if o is not None:
        me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0: bpy.data.meshes.remove(me)
def copy_obj(name):
    src = bpy.data.objects[name]; nm = PFX + name; fresh(nm)
    c = src.copy(); c.data = src.data.copy(); c.data.name = nm; c.name = nm
    coll.objects.link(c); c['review_of'] = name; RV['made'].append(nm); return c

# ------------------------------------------------------------------ centre plane (from the centre ring)
gs_src = bpy.data.objects['CKPT_Glareshield']; Ms = gs_src.matrix_world
P = [Ms @ v.co for v in gs_src.data.vertices]
nring = len(P) // NK
rc = min(range(nring), key=lambda r: abs(P[r * NK].x))
c0, c1 = P[rc * NK], P[rc * NK + 1]
Y0, Z0 = c0.y, c0.z; T = (c0.y - c1.y) / (c1.z - c0.z)          # y = Y0 - (z - Z0) * T
def yplane(z): return Y0 - (z - Z0) * T
# check the plane holds for every ring up to X0
dev = max(abs(P[r * NK + i].y - yplane(P[r * NK + i].z)) for r in range(nring) if abs(P[r * NK].x) <= X0 + 1e-4 for i in (0, 1))
RV['notes'].append('centre plane: y = %.4f - (z - %.4f) * %.4f (lean %.1f deg); rings |BL| <= %.2f deviate max %.2f mm'
                   % (Y0, Z0, T, math.degrees(math.atan(T)), X0, dev * 1000))

# ------------------------------------------------------------------ 1  glareshield rings
gs = copy_obj('CKPT_Glareshield'); me = gs.data; Mi = gs.matrix_world.inverted()
SH = {}                                        # ring -> (|x|, old k0, old k1, new k0 y, new k1 y)
mx = 0.0
for r in range(nring):
    ax = abs(P[r * NK].x)
    if not (X0 + 1e-4 < ax <= X1 + 1e-4): continue
    k0, k1 = P[r * NK].copy(), P[r * NK + 1].copy()
    n0, n1 = k0.copy(), k1.copy(); n0.y = yplane(k0.z); n1.y = yplane(k1.z)
    me.vertices[r * NK].co = Mi @ n0; me.vertices[r * NK + 1].co = Mi @ n1
    SH[r] = (ax, k0, k1, n0.y, n1.y); mx = max(mx, abs(n0.y - k0.y), abs(n1.y - k1.y))
me.update()
gs['detail'] = (str(gs.get('detail', '')) + ' | gs_flat_v1 (2026-10-17, the author: the panel the autopilot, chronos and warning lights sit on '
                '"should be perfectly flat on the front the whole way"): navy face |BL| %.2f-%.3f moved onto the centre face plane (was set back '
                'up to %.0f mm and vertical) - one flat face to the tips' % (X0, X1, mx * 1000))
RV['notes'].append('CKPT_Glareshield: %d rings moved onto the plane (max %.1f mm)' % (len(SH), mx * 1000))

# old / new face y at |x|, z (interpolated between the moved rings; 0 shift at and inboard of X0)
RINGS = sorted({(v[0], v[1].y, v[1].z, v[2].y, v[2].z) for v in SH.values()})
def shift(ax, z):
    if ax <= X0: return 0.0
    def at(t):
        _, y0, z0, y1, z1 = t
        yo = y0 if abs(z1 - z0) < 0.004 else y0 + (y1 - y0) * (z - z0) / (z1 - z0)
        return yplane(z) - yo
    if ax >= RINGS[-1][0]: return at(RINGS[-1])
    if ax <= RINGS[0][0]:                                         # between X0 (shift 0) and the first moved ring
        return at(RINGS[0]) * (ax - X0) / (RINGS[0][0] - X0)
    for a, b in zip(RINGS, RINGS[1:]):
        if a[0] <= ax <= b[0]:
            t = (ax - a[0]) / max(1e-6, b[0] - a[0]); return at(a) * (1 - t) + at(b) * t

# ------------------------------------------------------------------ 2  wedge outline beads
for S in ('L', 'R'):
    nm = 'CKPT_GSBead_' + S
    if nm not in bpy.data.objects: continue
    b = copy_obj(nm); Mb = b.matrix_world; Mbi = Mb.inverted(); m2 = 0.0
    for v in b.data.vertices:
        p = Mb @ v.co; d = shift(abs(p.x), p.z); p.y += d; v.co = Mbi @ p; m2 = max(m2, abs(d))
    b.data.update(); RV['notes'].append('%s: moved with the face (max %.1f mm)' % (nm, m2 * 1000))

# ------------------------------------------------------------------ 3  end pieces / ear trim that would poke through the moved face
zlo = min(min(v[1].z, v[2].z) for v in SH.values()) - 0.004; zhi = max(max(v[1].z, v[2].z) for v in SH.values()) + 0.004
for nm in ('CKPT_GSEnd_L', 'CKPT_GSEnd_R', 'CKPT_GSEar_L', 'CKPT_GSEar_R'):
    if nm not in bpy.data.objects: continue
    o = bpy.data.objects[nm]; Mo = o.matrix_world; Moi = Mo.inverted(); hits = []
    for v in o.data.vertices:
        p = Mo @ v.co
        if X0 <= abs(p.x) <= X1 + 0.004 and zlo <= p.z <= zhi and yplane(p.z) - 0.002 < p.y < 3.445:
            q = p.copy(); q.y = yplane(p.z) - 0.002; hits.append((v.index, Moi @ q))
    if not hits: RV['notes'].append('%s: nothing through the face' % nm); continue
    c = copy_obj(nm)
    for i, co in hits: c.data.vertices[i].co = co
    c.data.update(); RV['notes'].append('%s: %d vertices pushed behind the face plane' % (nm, len(hits)))

# ------------------------------------------------------------------ apply / park
if APPLY:
    for n in list(RV['made']):
        c = bpy.data.objects[n]; o = bpy.data.objects[c['review_of']]
        old = o.data; keep = old.name; old.name = keep + '_pre_gsflat'; old.use_fake_user = True
        o.data = c.data; o.data.name = keep
        if 'detail' in c.keys(): o['detail'] = c['detail']
        bpy.data.objects.remove(c, do_unlink=True)
    if not coll.objects: bpy.data.collections.remove(coll)
    bpy.data.objects['CKPT_Glareshield']['gsflat_applied'] = 'v1 navy face flat |BL| %.2f-%.3f' % (X0, X1)
    RV['applied'] = True
else:
    for n in RV['made']:
        o = bpy.data.objects[n]; o.hide_render = True; o.hide_viewport = True
result = RV
