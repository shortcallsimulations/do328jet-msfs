# DO328JET ext5 - texture-prep TOPOLOGY pass (after the freeze / clean): normals that bake correctly
#   sheets   back-to-back duplicate faces (same vertices, opposite winding = zero-thickness fins left by the applied booleans:
#            WING_Main spoiler-lip ends, MLG_Bay_L) and tiny folded faces (< 0.5 mm2) on same-direction edges are deleted, loose
#            edges / verts after them too. Accepted per object only if the winding errors drop and no open edge is added.
#   winding  faces wound against their neighbours (BAY_LPAir_Recess, LIGHT_LandingWell_L/R strips) are turned to match the largest
#            consistent region of their mesh (region parity over the manifold edges).
#   inside-out  closed meshes with a negative signed volume (ANT_VORLOC_L: every face pointed inward) are turned the right way out.
#   Shape-preserving: no vertex moves. Objects with custom split normals or shape keys are reported, never touched.
import bpy, bmesh, json
from collections import deque
TAG = 'EXT5_TOPO_R2'
SMALL = 0.5e-6        # m2

def _edge_state(bm):
    """flip = manifold edges whose two faces run it in the same direction; open = boundary edges; nonman = > 2 faces"""
    flip = openn = nonman = 0
    for e in bm.edges:
        k = len(e.link_loops)
        if k == 1: openn += 1
        elif k > 2: nonman += 1
        elif k == 2 and e.link_loops[0].vert == e.link_loops[1].vert: flip += 1
    return flip, openn, nonman
def _stats(bm):
    bm.verts.index_update(); f, o, n = _edge_state(bm)
    keys = {}
    for fc in bm.faces: keys.setdefault(frozenset(v.index for v in fc.verts), []).append(fc)
    dup = sum(len(v)-1 for v in keys.values() if len(v) > 1)
    return {'flip': f, 'open': o, 'nonman': n, 'dup': dup, 'faces': len(bm.faces)}
def _signed_volume(bm):
    """double precision about the centroid (mathutils Vectors are single precision: small parts far from the origin gave the wrong
    sign); returns (signed volume, |volume| / bounding-box volume)"""
    n = len(bm.verts)
    if n == 0: return 0.0, 0.0
    bm.verts.index_update()
    cx = sum(v.co.x for v in bm.verts)/n; cy = sum(v.co.y for v in bm.verts)/n; cz = sum(v.co.z for v in bm.verts)/n
    P = [(v.co.x-cx, v.co.y-cy, v.co.z-cz) for v in bm.verts]
    vol = 0.0
    for fc in bm.faces:
        ids = [v.index for v in fc.verts]; a0, a1, a2 = P[ids[0]]
        for i in range(1, len(ids)-1):
            b0, b1, b2 = P[ids[i]]; c0, c1, c2 = P[ids[i+1]]
            vol += a0*(b1*c2-b2*c1) + a1*(b2*c0-b0*c2) + a2*(b0*c1-b1*c0)
    vol /= 6.0
    ext = [max(p[k] for p in P) - min(p[k] for p in P) for k in range(3)]
    box = max(1e-12, ext[0]*ext[1]*ext[2])
    return vol, abs(vol)/box
def _inside_out(bm, s):
    """closed, manifold and clearly negative (> 2 % of the bounding box) -> inside out"""
    if s['open'] or s['nonman']: return False
    v, rel = _signed_volume(bm)
    return v < 0 and rel > 0.02

def fix_sheets(bm):
    bm.verts.index_update(); bm.faces.ensure_lookup_table()
    groups = {}
    for fc in bm.faces: groups.setdefault(frozenset(v.index for v in fc.verts), []).append(fc)
    kill = set()
    for fs in groups.values():
        if len(fs) < 2: continue
        # opposite winding pairs: same vertex set, normals opposite
        for i in range(len(fs)):
            for j in range(i+1, len(fs)):
                a, b = fs[i], fs[j]
                if a in kill or b in kill: continue
                if a.normal.dot(b.normal) < -0.5 or a.calc_area() < SMALL: kill.add(a); kill.add(b)
    for e in bm.edges:
        if len(e.link_loops) == 2 and e.link_loops[0].vert == e.link_loops[1].vert:
            for l in e.link_loops:
                if l.face.calc_area() < SMALL: kill.add(l.face)
    n = len(kill)
    if kill: bmesh.ops.delete(bm, geom=list(kill), context='FACES_ONLY')
    loose_e = [e for e in bm.edges if not e.link_faces]
    if loose_e: bmesh.ops.delete(bm, geom=loose_e, context='EDGES')
    loose_v = [v for v in bm.verts if not v.link_edges]
    if loose_v: bmesh.ops.delete(bm, geom=loose_v, context='VERTS')
    return n

def fix_winding(bm):
    bm.faces.ensure_lookup_table(); F = list(bm.faces); idx = {f: i for i, f in enumerate(F)}
    reg = [-1]*len(F); r = 0; sizes = []
    for s in range(len(F)):
        if reg[s] >= 0: continue
        q = deque([s]); reg[s] = r; c = 0
        while q:
            i = q.popleft(); c += 1
            for e in F[i].edges:
                if len(e.link_loops) != 2: continue
                l0, l1 = e.link_loops
                if l0.vert == l1.vert: continue                         # inconsistent edge = region border
                j = idx[l1.face] if l0.face is F[i] else idx[l0.face]
                if reg[j] < 0: reg[j] = r; q.append(j)
        sizes.append(c); r += 1
    # region graph with parity 1 across inconsistent edges
    adj = {}
    for e in bm.edges:
        if len(e.link_loops) != 2: continue
        l0, l1 = e.link_loops
        if l0.vert != l1.vert: continue
        a, b = reg[idx[l0.face]], reg[idx[l1.face]]
        if a == b: return {'non_orientable_region': a}
        adj.setdefault(a, set()).add(b); adj.setdefault(b, set()).add(a)
    par = {}
    for root in sorted(range(r), key=lambda k: -sizes[k]):              # each connected group keeps its largest region's winding
        if root in par: continue
        par[root] = 0; q = deque([root])
        while q:
            a = q.popleft()
            for b in adj.get(a, ()):
                if b not in par: par[b] = 1 - par[a]; q.append(b)
                elif par[b] == par[a]: return {'conflict': [a, b]}
    flip = [F[i] for i in range(len(F)) if par.get(reg[i], 0) == 1]
    if flip: bmesh.ops.reverse_faces(bm, faces=flip)
    return {'regions': r, 'flipped_faces': len(flip)}

def run(args=None):
    args = args or {}
    import _ext5_clean as C
    names = args.get('objects')
    tg = [bpy.data.objects[n] for n in names] if names else C.targets()
    out = {'tag': TAG, 'objects': {}, 'skipped': {}}
    done = set()
    for o in tg:
        me = o.data
        if me.name in done: continue
        done.add(me.name)
        if me.shape_keys: out['skipped'][o.name] = 'shape keys'; continue
        bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
        s0 = _stats(bm)
        if s0['flip'] == 0 and s0['dup'] == 0 and not _inside_out(bm, s0): bm.free(); continue
        if me.has_custom_normals: out['skipped'][o.name] = 'custom normals'; bm.free(); continue
        rec = {'before': s0}
        bk = bm.copy()
        if s0['dup'] or s0['flip']:
            rec['sheet_faces_deleted'] = fix_sheets(bm); bm.normal_update()
            s1 = _stats(bm)
            if not (s1['flip'] + s1['dup'] < s0['flip'] + s0['dup'] and s1['open'] <= s0['open']):
                bm.free(); bm = bk.copy(); rec['sheet_faces_deleted'] = 0; rec['sheets_rejected'] = s1
        s1 = _stats(bm)
        if s1['flip']:
            w = fix_winding(bm); rec['winding'] = w; bm.normal_update()
        s2 = _stats(bm)
        if _inside_out(bm, s2):
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces)); rec['inside_out'] = True; bm.normal_update()
        s3 = _stats(bm); rec['after'] = s3
        if s3['open'] > s0['open'] or s3['faces'] > s0['faces']:
            rec['rejected'] = True; bk.free(); bm.free(); out['objects'][o.name] = rec; continue
        bm.to_mesh(me); me.update(); bm.free(); bk.free()
        o['ext5_topo'] = TAG
        out['objects'][o.name] = rec
    out['summary'] = {'objects': len(out['objects']),
                      'flip_before': sum(r['before']['flip'] for r in out['objects'].values()),
                      'flip_after': sum(r['after']['flip'] for r in out['objects'].values()),
                      'dup_before': sum(r['before']['dup'] for r in out['objects'].values()),
                      'dup_after': sum(r['after']['dup'] for r in out['objects'].values()),
                      'inside_out': sorted(n for n, r in out['objects'].items() if r.get('inside_out')),
                      'rejected': sorted(n for n, r in out['objects'].items() if r.get('rejected'))}
    return out

def check(args=None):
    import _ext5_clean as C
    res = {}
    for o in C.targets():
        bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); s = _stats(bm)
        if s['flip'] or s['dup'] or _inside_out(bm, s): res[o.name] = s
        bm.free()
    return {'flagged': res}
