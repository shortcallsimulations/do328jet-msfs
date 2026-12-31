# DO328JET side circuit-breaker panels r8 (2026-10-22) - background builder.
# the author: "on the sideways circuit breaker panels the breakers are angled downwards not straight out (reference the breaker that's popped)"
# (TMJ Furnishing photo): the navy face is a stack of strips, each tilted to face down-inboard, the breakers square to their strip ->
# they point down.  Rebuilds CKPT_SideCBPanel_L (and the mirror _R) in place: same outline (r7: bezel 4.128-4.382 x 2.410-2.673,
# opening 4.150-4.360 x 2.446-2.651), same 5 materials, object / props untouched.
#   bezel: front 20 mm proud of the wall face (was 14), deep inner reveal down to 1.5 mm
#   6 strips (pitch 34 mm) tilted TILT deg down from the local wall face: top edge 1.5 mm proud, bottom edge ~20 mm, flat underside step
#   9 breakers per strip (photo; was 8), collar + head along the strip normal; legend bars above each breaker; white corner brackets
# usage: blender -b <main.blend> --python cb_build.py -- <out.blend>      (out next to main for apply, or under a review folder)
import bpy, bmesh, sys, os, json, math, hashlib, traceback
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
T = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(T, 'ltp_geo.py'), encoding='utf-8').read(), globals())     # Face (wall surface), rrect, inpoly, dpoly
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]
GRID = os.path.join(os.path.dirname(T), 'swd', 'swd_grid.json')
D = bpy.data; F = Face(GRID); R = {'sides': {}}
TILT = 28.0
Y0, Y1, Z0, Z1 = 4.150, 4.360, 2.446, 2.651          # opening (r7)
NS, NB = 6, 9
HB, HR = 0.020, 0.0015                                 # bezel front, reveal bottom / strip top edge (proud of the wall face)
MATS = ['M_CkLiner', 'M_CkPanel', 'M_OH_KnobLine', 'M_CBCollar', 'M_CBHead']

def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def Pw(y, z, h):                                       # LH coords: wall face point + h out into the cabin
    return np.array([F.FX(y, z), y, z]) - F.N(y, z) * h
class MB:
    def __init__(self): self.V, self.F, self.M, self.W = [], [], [], []
    def v(self, p): self.V.append(np.asarray(p, float)); return len(self.V) - 1
    def f(self, idx, mi, want): self.F.append(list(idx)); self.M.append(mi); self.W.append(np.asarray(want, float))
def ring(mb, poly, h):
    return [mb.v(Pw(y, z, h)) for (y, z) in poly]
def loft(mb, ra, rb, mi, want_fn):
    for k in range(len(ra)):
        k2 = (k + 1) % len(ra); c = (mb.V[ra[k]] + mb.V[rb[k2]]) / 2; mb.f([ra[k], ra[k2], rb[k2], rb[k]], mi, want_fn(c))
def patch(mb, outer, holes, h, mi, want, grid=0.02):
    """flat-ish cap at height h over a 2D outline with holes (CDT), facing want"""
    pts = list(outer); faces = [list(range(len(outer)))]; o = len(outer)
    for hl in holes: faces.append(list(range(o, o + len(hl)))); pts += hl; o += len(hl)
    ys = [p[0] for p in outer]; zs = [p[1] for p in outer]
    for y in np.arange(min(ys) + grid / 2, max(ys), grid):
        for z in np.arange(min(zs) + grid / 2, max(zs), grid):
            if inpoly((y, z), outer) and not any(inpoly((y, z), hl) for hl in holes) and dpoly((y, z), outer) > grid * 0.4 and all(dpoly((y, z), hl) > grid * 0.4 for hl in holes):
                pts.append((float(y), float(z)))
    vo, eo, fo, ov, oe, of = delaunay_2d_cdt([Vector(p) for p in pts], [], faces, 1, 1e-7, True)
    idx = [mb.v(Pw(p[0], p[1], h)) for p in vo]
    for f in fo:
        c = np.mean([vo[i] for i in f], axis=0)
        if any(inpoly((c[0], c[1]), hl) for hl in holes): continue          # hole interiors come back as 'inside' faces
        mb.f([idx[i] for i in f], mi, want(c))
    return idx, vo

def build_L():
    mb = MB(); outn = lambda c: -F.N(c[1], c[2])                    # outward (into the cabin) wall normal at a point
    BO = rrect(4.128, 4.382, 2.410, 2.673, 0.014, 0.014, 4); BI = rrect(Y0, Y1, Z0, Z1, 0.006, 0.006, 3)
    # bezel: front face (ring with the opening), outer wall to the wall face, inner reveal down to HR
    patch(mb, BO, [BI], HB, 0, lambda c2: -F.N(c2[0], c2[1]), grid=0.03)
    cy, cz = 4.255, 2.5415
    ro0, ro1 = ring(mb, BO, 0.0), ring(mb, BO, HB)
    loft(mb, ro1, ro0, 0, lambda c: np.array([0.0, c[1] - cy, c[2] - cz]))
    ri1, ri0 = ring(mb, BI, HB), ring(mb, BI, HR)
    loft(mb, ri1, ri0, 0, lambda c: np.array([0.0, cy - c[1], cz - c[2]]))
    # strips (M_CkPanel)
    pz = (Z1 - Z0) / NS; dh = pz * math.tan(math.radians(TILT)); ys = np.linspace(Y0 + 0.0015, Y1 - 0.0015, 15)
    brk = []; lab = []
    for s in range(NS):
        zt = Z1 - s * pz; zb = zt - pz
        def hs(z): return HR + (zt - z) / pz * dh
        zs_ = np.linspace(zt, zb, 7)
        grid = [[mb.v(Pw(y, z, hs(z))) for y in ys] for z in zs_]
        for i in range(len(zs_) - 1):
            for j in range(len(ys) - 1):
                c = mb.V[grid[i][j]]; tz = mb.V[grid[i + 1][j]] - mb.V[grid[i][j]]; ty = mb.V[grid[i][j + 1]] - mb.V[grid[i][j]]
                n = np.cross(ty, tz); n = n if n @ outn(c) > 0 else -n
                mb.f([grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]], 1, n)
        # underside step at zb: from the strip's bottom edge (hs(zb)) back to HR, facing down
        st = [mb.v(Pw(y, zb, HR)) for y in ys]
        for j in range(len(ys) - 1): mb.f([grid[-1][j], grid[-1][j + 1], st[j + 1], st[j]], 1, np.array([0, 0, -1.0]))
        # end caps (triangles in the y = const planes)
        for jj, sg in ((0, -1.0), (len(ys) - 1, 1.0)):
            col = [grid[i][jj] for i in range(len(zs_))] + [st[jj]]
            mb.f(col, 1, np.array([0, sg, 0]))
        # breakers: on the lower part of the strip, along the strip normal
        zbk = zt - 0.62 * pz; e = 0.0015
        for j in range(NB):
            y = Y0 + 0.020 + j * (Y1 - Y0 - 0.040) / (NB - 1)
            p = Pw(y, zbk, hs(zbk)); ty = Pw(y + e, zbk, hs(zbk)) - Pw(y - e, zbk, hs(zbk)); tz = Pw(y, zbk + e, hs(zbk + e)) - Pw(y, zbk - e, hs(zbk - e))
            n = np.cross(ty, tz); n /= np.linalg.norm(n); n = n if n @ outn(p) > 0 else -n
            brk.append((p, n))
            # legend bars: two short lines above the breaker (text stand-ins) on the strip face
            for (z0_, z1_, w) in ((zt - 0.0075, zt - 0.0095, 0.0070), (zt - 0.0115, zt - 0.0130, 0.0050)):
                q = [Pw(y - w, z0_, hs(z0_) + 0.0004), Pw(y + w, z0_, hs(z0_) + 0.0004), Pw(y + w, z1_, hs(z1_) + 0.0004), Pw(y - w, z1_, hs(z1_) + 0.0004)]
                ii = [mb.v(x) for x in q]; tz2 = q[3] - q[0]; ty2 = q[1] - q[0]; nn = np.cross(ty2, tz2); nn = nn if nn @ outn(q[0]) > 0 else -nn
                mb.f(ii, 2, nn)
        # white corner brackets at both ends (photo): vertical tick + short horizontal line near the strip's top
        for (ya, yb_, za, zb2) in ((Y0 + 0.004, Y0 + 0.0052, zt - 0.004, zt - 0.0145), (Y0 + 0.004, Y0 + 0.0135, zt - 0.0133, zt - 0.0145),
                                   (Y1 - 0.0052, Y1 - 0.004, zt - 0.004, zt - 0.0145), (Y1 - 0.0135, Y1 - 0.004, zt - 0.0133, zt - 0.0145)):
            q = [Pw(ya, za, hs(za) + 0.0004), Pw(yb_, za, hs(za) + 0.0004), Pw(yb_, zb2, hs(zb2) + 0.0004), Pw(ya, zb2, hs(zb2) + 0.0004)]
            ii = [mb.v(x) for x in q]; nn = np.cross(q[1] - q[0], q[3] - q[0]); nn = nn if nn @ outn(q[0]) > 0 else -nn
            mb.f(ii, 2, nn)
    # breakers (collar M_CBCollar + head M_CBHead), 12-sided
    for (p, n) in brk:
        u = np.cross(n, [0, 0, 1.0]); u /= np.linalg.norm(u); w = np.cross(n, u)
        def cyl(base, r, hgt, mi, seg, cap=True):
            r0 = [mb.v(base + (u * math.cos(2 * math.pi * k / seg) + w * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)]
            r1 = [mb.v(base + n * hgt + (u * math.cos(2 * math.pi * k / seg) + w * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)]
            for k in range(seg):
                k2 = (k + 1) % seg; c = (mb.V[r0[k]] + mb.V[r1[k2]]) / 2; mb.f([r0[k], r0[k2], r1[k2], r1[k]], mi, c - base - n * ((c - base) @ n))
            if cap: mb.f(r1, mi, n)
        cyl(p - n * 0.0005, 0.0056, 0.0030, 3, 6)
        cyl(p + n * 0.0025, 0.0040, 0.0085, 4, 12)
    return mb

def to_mesh(mb, s, name):
    me = D.meshes.new(name); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    vs = [bm.verts.new((s * p[0], p[1], p[2])) for p in mb.V]
    for f, mi, wnt in zip(mb.F, mb.M, mb.W):
        try: fc = bm.faces.new([vs[i] for i in f])
        except ValueError: continue
        fc.material_index = mi; fc.normal_update(); wv = Vector((s * wnt[0], wnt[1], wnt[2]))
        if fc.normal.dot(wv) < 0: fc.normal_flip()
        fc.smooth = mi in (3, 4)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.y * 4.0, l.vert.co.z * 4.0)
    bm.to_mesh(me); bm.free()
    for m in MATS: me.materials.append(D.materials[m])
    me.set_sharp_from_angle(angle=math.radians(35))
    return me

try:
    R['base_md5'] = md5(D.filepath)
    mb = build_L()
    for s, sd in ((1, 'L'), (-1, 'R')):
        o = D.objects['CKPT_SideCBPanel_' + sd]
        if o.animation_data and o.animation_data.action: raise RuntimeError(o.name + ' has an action')
        if any(abs(c) > 1e-9 for c in o.location) or any(abs(c) > 1e-9 for c in o.rotation_euler) or any(abs(c - 1) > 1e-9 for c in o.scale):
            raise RuntimeError(o.name + ' is not at identity (mesh is built in world coords)')
        old = o.data; me = to_mesh(mb, s, 'CKPT_SideCBPanel_%s_r8' % sd); o.data = me
        if old.users == 0: D.meshes.remove(old)
        cnt = {}
        for p in me.polygons: cnt[MATS[p.material_index]] = cnt.get(MATS[p.material_index], 0) + 1
        xs = [v.co.x for v in me.vertices]
        R['sides'][sd] = {'faces': len(me.polygons), 'tris': sum(len(p.vertices) - 2 for p in me.polygons), 'per_mat': cnt, 'x_range': [round(min(xs), 4), round(max(xs), 4)]}
        o['cb_r8'] = True
    R['params'] = {'tilt_deg': TILT, 'strips': NS, 'per_strip': NB, 'bezel_front_mm': HB * 1000}
    if os.path.normcase(os.path.dirname(OUT)) == os.path.normcase(os.path.dirname(D.filepath)) or 'review' in OUT.lower():
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=OUT); R['new_md5'] = md5(OUT); R['ok'] = True
    else: raise RuntimeError('out must sit next to the main file or under a review folder')
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(OUT + '.json', 'w'), indent=1); print('CB8_DONE', R.get('ok'), R.get('err', '')[-300:])
