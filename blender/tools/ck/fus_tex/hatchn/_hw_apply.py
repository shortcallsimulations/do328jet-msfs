# Exit-hatch window walls: proper UV strip (2026-10-23).  HATCH_TypeIII_L / _R are 24 mm shells; the window cut-out wall ring
# (flat faces, top loop on the outer skin, bottom loop on the inner skin) was side-projected onto a sliver (~85 px/m against 383 for
# the skin) and shows a saw-tooth edge with the baked maps.  This keeps every top-loop UV where the outer skin has it (continuous) and
# unfolds the wall into the empty window hole of the UV layout: bottom UV = top-partner UV + (towards the window's UV centre) x rho x
# wall length, rho = the hatch skin's own texel density.  UV_TEX only: no geometry, normals or other objects change.
#   blender -b <main.blend> --python _hw_apply.py -- apply_bg <out.blend> <report.json>   (main md5 guard; saves the copy only)
#   or exec + fix() in-process (renderer).
import bpy, bmesh, sys, json, hashlib, math
import numpy as np
from mathutils import Vector
MAIN_MD5 = '56fcbb3cf6e93b8f38a18d63120c4bcc'
EXPECT = {'HATCH_TypeIII_L': {'verts': 641, 'polys': 751, 'wall_faces': 68},
          'HATCH_TypeIII_R': {'verts': 1752, 'polys': 1910, 'wall_faces': 109}}
R8 = 8192
GAP = 3.0 / R8      # v2: the strip starts 3 px inside the skin's edge (own island) - a welded hinge put skin and wall in the same
                    # texels and the 2x2-subsampled normal bake gave a 1-texel line of tilted normals along the window edge

def _components(bm, idx):
    seen = set(); comps = []
    for fi in idx:
        if fi in seen: continue
        st = [bm.faces[fi]]; seen.add(fi); comp = []
        while st:
            g = st.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index in idx and h.index not in seen: seen.add(h.index); st.append(h)
        comps.append(comp)
    return comps

def _tri_area2(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])

def fix_hatch_window(o):
    me = o.data; ex = EXPECT[o.name]; sg = 1 if o.name.endswith('_L') else -1
    if (len(me.vertices), len(me.polygons)) != (ex['verts'], ex['polys']): raise RuntimeError('mesh changed: ' + o.name)
    Mw = o.matrix_world; M3 = Mw.to_3x3()
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    uvl = bm.loops.layers.uv['UV_TEX']
    wn = lambda f: (M3 @ f.normal).normalized()
    outer = lambda f: f.smooth and sg * wn(f).x > 0.5
    inner = lambda f: f.smooth and sg * wn(f).x < -0.5
    flat = set(f.index for f in bm.faces if not f.smooth)
    comps = _components(bm, flat)
    def ext(c):
        W = np.array([tuple(Mw @ v.co) for g in c for v in g.verts]); return float(np.linalg.norm((W.max(0) - W.min(0))[1:]))
    comps.sort(key=ext); wall = comps[0]
    if len(wall) != ex['wall_faces'] or ext(wall) > 0.6: raise RuntimeError('window wall not found as expected: %s %d %.3f' % (o.name, len(wall), ext(wall)))
    wset = set(f.index for f in wall)
    verts = {v for g in wall for v in g.verts}
    top = [v for v in verts if any(outer(f) for f in v.link_faces)]
    bot = [v for v in verts if v not in top]
    if not all(any(inner(f) for f in v.link_faces) for v in bot): raise RuntimeError('wall vertex on neither skin: ' + o.name)
    # skin UV at each top vertex (from the outer-skin loops) - the wall's top edge keeps exactly these
    skin_uv = {}
    for v in top:
        us = [Vector(l[uvl].uv) for l in v.link_loops if outer(l.face)]
        skin_uv[v] = sum(us, Vector((0, 0))) / len(us)
        spread = max((u - skin_uv[v]).length for u in us)
        if spread > 1e-6: raise RuntimeError('outer skin UV split at a window vertex: ' + o.name)
    c = sum(skin_uv.values(), Vector((0, 0))) / len(top)
    # rho: the hatch outer skin's texel density (UV per metre)
    a2 = a3 = 0.0
    for f in bm.faces:
        if not outer(f): continue
        ls = f.loops
        for i in range(1, len(ls) - 1):
            u0, u1, u2 = ls[0][uvl].uv, ls[i][uvl].uv, ls[i + 1][uvl].uv
            a2 += abs(_tri_area2(u0, u1, u2)) / 2
            p0, p1, p2 = (Mw @ ls[0].vert.co), (Mw @ ls[i].vert.co), (Mw @ ls[i + 1].vert.co)
            a3 += (p1 - p0).cross(p2 - p0).length / 2
    rho = math.sqrt(a2 / a3)
    Wt = {v: Mw @ v.co for v in verts}
    # the top loop as an ordered closed ring (edges of wall faces with both ends on the skin)
    tset = set(top); nb = {v: set() for v in top}
    for g in wall:
        for e in g.edges:
            a, b = e.verts
            if a in tset and b in tset: nb[a].add(b); nb[b].add(a)
    if any(len(s) != 2 for s in nb.values()): raise RuntimeError('top loop is not a simple ring: ' + o.name)
    ring = [top[0]]; prev = None
    while True:
        nxt = [q for q in nb[ring[-1]] if q is not prev][0]
        if nxt is ring[0]: break
        prev = ring[-1]; ring.append(nxt)
    if len(ring) != len(top): raise RuntimeError('top ring incomplete: ' + o.name)
    # each bottom vertex: closest point on the top ring polyline (3D) -> interpolated skin UV, pushed into the hole by rho x distance
    new_uv = {}; hs = []
    for t in top:
        d = (c - skin_uv[t]); d.normalize(); new_uv[t] = skin_uv[t] + d * GAP
    for v in bot:
        best = None
        for i in range(len(ring)):
            a, b = ring[i], ring[(i + 1) % len(ring)]
            ab = Wt[b] - Wt[a]; lam = max(0.0, min(1.0, (Wt[v] - Wt[a]).dot(ab) / max(ab.length_squared, 1e-18)))
            q = Wt[a] + ab * lam; dist = (Wt[v] - q).length
            if best is None or dist < best[0]: best = (dist, a, b, lam)
        h, a, b, lam = best; hs.append(h)
        ut = skin_uv[a].lerp(skin_uv[b], lam); d = (c - ut); d.normalize()
        new_uv[v] = ut + d * (GAP + rho * h)
    # density + orientation before / after
    def stats():
        dens = []; sgn = []
        for g in wall:
            ls = g.loops
            for i in range(1, len(ls) - 1):
                u0, u1, u2 = ls[0][uvl].uv, ls[i][uvl].uv, ls[i + 1][uvl].uv
                p0, p1, p2 = Wt[ls[0].vert], Wt[ls[i].vert], Wt[ls[i + 1].vert]
                A3 = (p1 - p0).cross(p2 - p0).length / 2; A2 = _tri_area2(u0, u1, u2) / 2
                if A3 > 1e-6: dens.append(math.sqrt(abs(A2) / A3) * R8); sgn.append(A2)   # ignore 3D slivers under 1 mm2 (R has two near-zero triangles)
        dens = np.array(dens); sgn = np.array(sgn)
        return {'px_m_p10': round(float(np.percentile(dens, 10)), 1), 'px_m_p50': round(float(np.percentile(dens, 50)), 1),
                'px_m_min': round(float(dens.min()), 1), 'pos': int((sgn > 1e-14).sum()), 'neg': int((sgn < -1e-14).sum()), 'zero': int((np.abs(sgn) <= 1e-14).sum())}
    before = stats()
    for g in wall:
        for l in g.loops: l[uvl].uv = new_uv[l.vert]
    after = stats()
    # overlap of the new wall strip with any other face of this object (raster at 8K around the window)
    U = np.array([tuple(new_uv[v]) for v in verts]); lo = np.floor(U.min(0) * R8).astype(int) - 2; hi = np.ceil(U.max(0) * R8).astype(int) + 2
    Wd, Hd = hi - lo
    def cover(faces):
        gmask = np.zeros((Hd, Wd), np.int16)
        for g in faces:
            ls = g.loops
            for i in range(1, len(ls) - 1):
                p = np.array([tuple(ls[0][uvl].uv), tuple(ls[i][uvl].uv), tuple(ls[i + 1][uvl].uv)]) * R8 - lo
                x0, y0 = np.maximum(np.floor(p.min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(p.max(0)).astype(int), [Wd, Hd])
                if x1 <= x0 or y1 <= y0: continue
                xs, ys = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5); P = np.stack([xs.ravel(), ys.ravel()], 1)
                v0 = p[1] - p[0]; v1 = p[2] - p[0]; dd = v0[0] * v1[1] - v0[1] * v1[0]
                if abs(dd) < 1e-12: continue
                w = P - p[0]; b1 = (w[:, 0] * v1[1] - w[:, 1] * v1[0]) / dd; b2 = (v0[0] * w[:, 1] - v0[1] * w[:, 0]) / dd
                ins = (b1 >= 0) & (b2 >= 0) & (b1 + b2 <= 1)
                gmask[(P[ins, 1] - 0.5).astype(int), (P[ins, 0] - 0.5).astype(int)] += 1
        return gmask
    gw = cover(wall); go = cover([f for f in bm.faces if f.index not in wset])
    overlap = int(((gw > 0) & (go > 0)).sum()); self_multi = int((gw > 1).sum())
    offs = [(Vector(l[uvl].uv) - skin_uv[l.vert]).length * R8 for g in wall for l in g.loops if l.vert in skin_uv]; cont = (min(offs), max(offs))
    bm.to_mesh(me); me.update(); bm.free()
    return {'obj': o.name, 'wall_faces': len(wall), 'top': len(top), 'bottom': len(bot), 'wall_len_mm': [round(min(hs) * 1000, 1), round(max(hs) * 1000, 1)],
            'rho_px_m': round(rho * R8, 1), 'uv_centre': [round(c.x, 5), round(c.y, 5)], 'strip_px': [int(Wd), int(Hd)],
            'before': before, 'after': after, 'overlap_px_with_other_faces': overlap, 'strip_self_overlap_px': self_multi,
            'top_edge_gap_px': [round(cont[0], 4), round(cont[1], 4)]}

def fix():
    return [fix_hatch_window(bpy.data.objects[n]) for n in ('HATCH_TypeIII_L', 'HATCH_TypeIII_R')]

if __name__ == '__main__' and '--' in sys.argv:
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'apply_bg':
        OUT, REP = a[1], a[2]
        md5 = hashlib.md5(open(bpy.data.filepath, 'rb').read()).hexdigest()
        if md5 != MAIN_MD5: raise SystemExit('main md5 mismatch ' + md5)
        rep = {'src': bpy.data.filepath, 'src_md5': md5, 'hatches': fix()}
        bad = [r['obj'] for r in rep['hatches'] if r['overlap_px_with_other_faces'] or r['after']['neg'] or r['after']['zero'] or abs(r['top_edge_gap_px'][0] - GAP * R8) > 0.01 or abs(r['top_edge_gap_px'][1] - GAP * R8) > 0.01]
        rep['ok'] = not bad; rep['bad'] = bad
        if not bad:
            bpy.ops.wm.save_as_mainfile(filepath=OUT); rep['out'] = OUT
            rep['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
        json.dump(rep, open(REP, 'w'), indent=1); print('HW_APPLY_DONE', rep['ok'])
