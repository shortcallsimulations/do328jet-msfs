# DO328JET review build r3 (2026-11-16, the author's squawks after the seat / doorway match).  Background, on the fa_door_r1 review copy; saves a NEW
# review copy (+ .json with base_md5 = the main it started from).  Main is never touched.
#   blender -b D:\do328_work\fa\fa_door_r1.blend --python fa_r3_build.py -- <main.blend> <out.blend>
# A  (interior) jump seat: headrest + back to the wall edge (the author on the pano match: "the headrest should be at the edge of the wall").
#    Pano: headrest BL 0.198-0.414, back 0.197-~0.485.  CAB_FASeatCushions components: headrest (min WL >= 2.83) x-mapped onto
#    [0.198, 0.418], everything else (back, bolsters, seams, straps, buckle) onto [0.198, 0.488].  Seat unit / pan / panel unchanged.
# B  (exterior) main-door jamb linings: FUS_DoorFrameMain_L's forward / aft jamb linings end on a straight plane (BL 0.94 at WL 1.8 -> 0.757
#    at 3.35) that sticks up to 24 cm past the curved cabin wall (the author: "what's this circled area that cuts through the frame").  Each jamb
#    is compressed towards the skin so its inner edge ends LIP outboard... i.e. 1 cm proud of the CAB_Liner surface (x' = outer - (outer - x) *
#    (outer - newInner) / (outer - inner), per 2-cm WL bin; stops and flange keep their relative positions).
# C  (exterior) wing de-ice boots: WING_DeiceBoot_L/R start at |BL| 1.36; the leading edge runs on to the dorsal fairing (~0.95) - the author
#    ("the innermost part of the deice boots are missing"; FCOM 12 ice-protection plan: boots from the fuselage out).  The boot's root end
#    cap is removed and its 38-vertex end ring extruded inboard ring by ring, each ring translated with the leading edge (ray-cast on
#    WING_Main: LE station / height at that BL); new cap; rings that would cut into the dorsal fairing are not added.
import bpy, bmesh, sys, os, json, time, hashlib, traceback
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; MAINF, OUT = a[0], a[1]
D = bpy.data; sc = bpy.context.scene; R = {'src': D.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': []}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def world_bvh(o):
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = ev.matrix_world
    b = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons]); ev.to_mesh_clear(); return b
def fp():
    out = {}
    for o in D.objects:
        if o.type != 'MESH': continue
        me = o.data; arr = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', arr)
        out[o.name] = (len(me.vertices), len(me.polygons), round(float(arr.sum()), 5), tuple(round(x, 5) for x in o.matrix_world.translation))
    return out
def overlaps(pairs, frames):
    res = {}
    for f in frames:
        sc.frame_set(f); B = {}
        for p, q in pairs:
            if D.objects.get(p) is None or D.objects.get(q) is None: continue
            for n in (p, q):
                if n not in B: B[n] = world_bvh(D.objects[n])
            k = len(B[p].overlap(B[q]))
            if k: res.setdefault(str(f), {})[p + '|' + q] = k
    sc.frame_set(0); return res
try:
    R['src_md5'] = md5f(D.filepath); R['base_md5'] = md5f(MAINF)
    J = json.load(open(D.filepath + '.json'))
    if J.get('new_md5') != R['src_md5'] or J.get('base_md5') != R['base_md5']: R['problems'].append('chain: fa_door_r1 json does not match')
    sc.frame_set(0); F0 = fp()
    DOORP = ['DOOR_Main_L', 'DOOR_MainStairs_L', 'DOOR_MainStructure_L', 'DOOR_MainFlipStep_L', 'DOOR_MainFlipStepUnder_L', 'DOOR_MainRails_L', 'DOOR_MainRailsStowed_L']
    PAIRS = [(d, 'FUS_DoorFrameMain_L') for d in DOORP] + [('CAB_FASeatCushions', n) for n in ('CAB_FASeatUnit', 'CAB_PartitionFwd', 'CAB_FCD_JambL', 'CAB_Liner')] \
          + [(b, n) for b in ('WING_DeiceBoot_L', 'WING_DeiceBoot_R') for n in ('FUS_DorsalQuad', 'FUS_Dorsal', 'FUS_Fuselage', 'WING_Main')]
    FR = [0, 25, 50, 75, 100]
    R['ov_old'] = overlaps(PAIRS, FR)
    # ============================================================ A. seat cushions
    o = D.objects['CAB_FASeatCushions']; me = o.data; mw = o.matrix_world; mwi = mw.inverted()
    par = list(range(len(me.vertices)))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for p in me.polygons:
        vs = list(p.vertices)
        for v in vs[1:]:
            x, y = find(vs[0]), find(v)
            if x != y: par[x] = y
    comps = {}
    for v in me.vertices: comps.setdefault(find(v.index), []).append(v.index)
    W = np.array([(mw @ v.co)[:] for v in me.vertices])
    head = [i for c in comps.values() if W[c, 2].min() >= 2.83 for i in c]
    back = [i for c in comps.values() if W[c, 2].min() < 2.83 for i in c]
    hx0, hx1 = float(W[head, 0].min()), float(W[head, 0].max()); bx0, bx1 = float(W[back, 0].min()), float(W[back, 0].max())
    R['seat_before'] = {'head': [round(hx0, 4), round(hx1, 4)], 'back': [round(bx0, 4), round(bx1, 4)], 'n_head_comp': sum(1 for c in comps.values() if W[c, 2].min() >= 2.83), 'n_comp': len(comps)}
    HT, BT = (0.198, 0.418), (0.198, 0.488)
    for idx, (s0, s1), (t0, t1) in ((head, (hx0, hx1), HT), (back, (bx0, bx1), BT)):
        for i in idx:
            w = Vector(W[i]); w.x = t0 + (w.x - s0) * (t1 - t0) / (s1 - s0); me.vertices[i].co = mwi @ w
    me.update()
    W2 = np.array([(mw @ v.co)[:] for v in me.vertices])
    R['seat_after'] = {'head': [round(float(W2[head, 0].min()), 4), round(float(W2[head, 0].max()), 4)], 'back': [round(float(W2[back, 0].min()), 4), round(float(W2[back, 0].max()), 4)]}
    o['fa_r3'] = 'headrest BL 0.198-0.418, back 0.198-0.488 (entrance pano, 2026-11-16)'
    # ============================================================ B. main-door jamb linings
    # The jamb walls are long faces with vertex rows only at a few heights (bottom / stops / top), so first cut the jamb faces with horizontal
    # planes every 4 cm, then pull every vertex that lies inside the cabin (BL < liner surface) out to 3 mm behind the CAB_Liner surface at
    # its height.  Only vertices inside the cabin move, and only towards the skin (into the region the jamb already fills) - the closed door
    # and the stops behind the liner keep their clearances.  The flattened strip sits hidden behind the liner and its reveal.
    BEHIND = 0.003
    fr = D.objects['FUS_DoorFrameMain_L']; fme = fr.data; fmw = fr.matrix_world
    if max(abs(fmw[i][j] - (1.0 if i == j else 0.0)) for i in range(4) for j in range(4)) > 1e-6: R['problems'].append('FUS_DoorFrameMain_L has a transform')
    lin = world_bvh(D.objects['CAB_Liner'])
    def liner_x(sta, z):
        loc, n, i, d = lin.ray_cast(Vector((0.0, sta, z)), Vector((1, 0, 0)), 2.0)
        return None if loc is None else loc.x
    bm = bmesh.new(); bm.from_mesh(fme)
    def jamb_faces():
        out = []
        for f in bm.faces:
            c = f.calc_center_median()
            if (c.y < 5.30 or c.y > 5.65) and 0.3 < c.x < 1.25 and 1.70 < c.z < 3.50: out.append(f)
        return out
    nf0 = len(bm.faces); prot0 = {'fwd': 0.0, 'aft': 0.0}
    for f in jamb_faces():
        for v in f.verts:
            side = 'fwd' if v.co.y < 5.30 else 'aft'; lx = liner_x(5.00 if side == 'fwd' else 5.95, v.co.z)
            if lx is not None: prot0[side] = max(prot0[side], lx - v.co.x)
    DZ = 0.02
    for z in np.arange(1.78, 3.46 + 1e-6, DZ):
        fs = jamb_faces(); geom = list(set([e for f in fs for e in f.edges] + [v for f in fs for v in f.verts])) + fs
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0.0, 0.0, float(z)), plane_no=(0.0, 0.0, 1.0))
    # in each 2-cm band cut the jamb along the liner surface (plane x = liner at mid-band), then drop what lies inside the cabin.  Nothing is
    # moved, material is only removed - so no new contact with the closed door is possible.
    cut = {'fwd': 0, 'aft': 0}
    for side, sta_l in (('fwd', 5.00), ('aft', 5.95)):
        for z in np.arange(1.78, 3.46, DZ):
            zc = float(z) + DZ / 2; lx = liner_x(sta_l, zc)
            if lx is None: continue
            fs = [f for f in jamb_faces() if ((f.calc_center_median().y < 5.30) == (side == 'fwd')) and z <= f.calc_center_median().z < z + DZ]
            if not fs: continue
            if min(v.co.x for f in fs for v in f.verts) >= lx: continue
            geom = list(set([e for f in fs for e in f.edges] + [v for f in fs for v in f.verts])) + fs
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(lx, 0.0, 0.0), plane_no=(1.0, 0.0, 0.0))
            fs2 = [f for f in jamb_faces() if ((f.calc_center_median().y < 5.30) == (side == 'fwd')) and z <= f.calc_center_median().z < z + DZ]
            dead = [f for f in fs2 if f.calc_center_median().x < lx - 0.0005]
            if dead: bmesh.ops.delete(bm, geom=dead, context='FACES'); cut[side] += len(dead)
    moved = cut
    bm.to_mesh(fme); fme.update(); nf1 = len(bm.faces); bm.free()
    after = {}; offenders = []
    FW2 = np.array([v.co[:] for v in fme.vertices])
    for side, sel, sta_l in (('fwd', FW2[:, 1] < 5.16, 5.00), ('aft', FW2[:, 1] > 5.80, 5.95)):     # the jamb walls (not the sill / header corners)
        worst = -1.0
        for z in np.arange(1.86, 3.30, 0.01):
            k = sel & (np.abs(FW2[:, 2] - z) < 0.006) & (FW2[:, 0] > 0.3) & (FW2[:, 0] < 1.25)
            lx = liner_x(sta_l, float(z))
            if k.any() and lx is not None:
                worst = max(worst, lx - float(FW2[k, 0].min()))
                for q in np.where(k)[0]:
                    if lx - FW2[q, 0] > 0.003: offenders.append((side, round(float(FW2[q, 0]), 3), round(float(FW2[q, 1]), 3), round(float(FW2[q, 2]), 3), round(lx, 3)))
        after[side] = round(worst, 4)
    R['jamb'] = {'faces': [nf0, nf1], 'faces_removed': moved, 'max_protrusion_before': {k: round(v, 4) for k, v in prot0.items()}, 'max_protrusion_after': after}
    R['jamb']['offenders'] = sorted(set(offenders))[:40]; R['jamb']['n_offenders'] = len(set(offenders))
    for s_ in ('fwd', 'aft'):
        if after[s_] > 0.012: R['problems'].append('jamb %s still %.3f m inside the liner' % (s_, after[s_]))
    fr['jamb_trim_r1'] = 'jamb linings cut off at the CAB_Liner surface (2-cm bands; were up to ~11-24 cm inside the cabin), 2026-11-16'
    # ============================================================ C. boot root extensions
    wing = world_bvh(D.objects['WING_Main']); dors = [world_bvh(D.objects[n]) for n in ('FUS_DorsalQuad', 'FUS_Dorsal') if D.objects.get(n)]
    def le_at(bl):
        loc, n, i, d = wing.ray_cast(Vector((bl, 8.3, 3.886)), Vector((0, 1, 0)), 3.0)
        return None if loc is None else (loc.y, loc.z)
    STEPS = [1.30, 1.24, 1.18, 1.12, 1.06, 1.02, 0.99, 0.96, 0.94]
    R['boot'] = {}
    for bn, sg in (('WING_DeiceBoot_L', 1.0), ('WING_DeiceBoot_R', -1.0)):
        bo = D.objects[bn]; bme = bo.data; bmw = bo.matrix_world; bmwi = bmw.inverted()
        mi = [s.material.name if s.material else None for s in bo.material_slots].index('M_DeiceBoot')
        bm = bmesh.new(); bm.from_mesh(bme); bm.verts.ensure_lookup_table(); uvl = bm.loops.layers.uv.get('UV_TEX')
        xs = [(bmw @ v.co).x * sg for v in bm.verts]; x0 = min(xs)
        ring = [v for v in bm.verts if abs((bmw @ v.co).x * sg - x0) < 1e-4]
        rs = set(ring); caps = [f for f in bm.faces if all(v in rs for v in f.verts)]
        uv0 = {}
        if uvl:
            for v in ring:
                for l in v.link_loops:
                    if l.face not in caps: uv0[v] = tuple(l[uvl].uv); break
        bmesh.ops.delete(bm, geom=caps, context='FACES_ONLY')
        wires = [e for e in bm.edges if not e.link_faces]
        if wires: bmesh.ops.delete(bm, geom=wires, context='EDGES')
        edges = [e for e in bm.edges if e.is_boundary and all(v in rs for v in e.verts)]
        le0 = le_at(x0)
        cur_x = x0; cur_le = le0; cur_edges = edges; src_of = {v: v for v in ring}; added = []
        for t in STEPS:
            if t >= cur_x - 1e-4: continue
            le = le_at(t)
            if le is None or cur_le is None: break
            ret = bmesh.ops.extrude_edge_only(bm, edges=cur_edges)
            nv = [g for g in ret['geom'] if isinstance(g, bmesh.types.BMVert)]
            ne = [g for g in ret['geom'] if isinstance(g, bmesh.types.BMEdge)]
            nf = [g for g in ret['geom'] if isinstance(g, bmesh.types.BMFace)]
            dW = Vector(((t - cur_x) * sg, le[0] - cur_le[0], le[1] - cur_le[1]))
            for v in nv:
                w = bmw @ v.co; v.co = bmwi @ (w + dW)
            # this ring must not cut into the dorsal fairing (test the new verts)
            inside = 0
            for v in nv:
                w = bmw @ v.co
                for bv in dors:
                    hit = bv.find_nearest(w)
                    if hit[0] is not None and hit[3] < 0.004: inside += 1; break
            if inside:
                bmesh.ops.delete(bm, geom=nv, context='VERTS'); R['boot'].setdefault(bn, {})['stopped_at'] = (t, inside); break
            for f in nf: f.material_index = mi; f.smooth = True
            # map new verts to their ring source for the UVs (extrusion keeps order: match by nearest translated position)
            olds = [e.verts for e in cur_edges]
            added.append(t); cur_x = t; cur_le = le
            cur_edges = [e for e in ne if e.is_boundary]
        # cap the new end
        bnd = [e for e in bm.edges if e.is_boundary]
        if bnd:
            r = bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
            for f in r['faces']: f.material_index = mi; f.smooth = False
        # UVs for the new faces: take the root ring's UV of the nearest ring vertex in the (y, z) section
        if uvl and uv0:
            P0 = [(np.array(((bmw @ v.co).y, (bmw @ v.co).z)), uv0[v]) for v in uv0]
            for f in bm.faces:
                for l in f.loops:
                    w = bmw @ l.vert.co
                    if w.x * sg < x0 - 1e-4:
                        le = le_at(abs(w.x)); q = np.array((w.y - (le[0] - le0[0]), w.z - (le[1] - le0[1]))) if le else np.array((w.y, w.z))
                        l[uvl].uv = min(P0, key=lambda p: float(((p[0] - q) ** 2).sum()))[1]
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(bme); bme.update(); bm.free()
        bo['boot_root_r1'] = 'root extension |BL| %.2f -> %.2f along the LE (FCOM 12 plan), 2026-11-16' % (x0, cur_x)
        nb = bmesh.new(); nb.from_mesh(bme)
        R['boot'].setdefault(bn, {}).update({'from': round(x0, 3), 'to': round(cur_x, 3), 'rings': added, 'boundary_edges': sum(1 for e in nb.edges if e.is_boundary),
                                            'nonmanifold': sum(1 for e in nb.edges if not e.is_manifold), 'faces': len(bme.polygons)})
        nb.free()
        if R['boot'][bn]['boundary_edges'] or R['boot'][bn]['nonmanifold']: R['problems'].append(bn + ' not closed after the extension')
    # boot shell clearance to the wing skin: old root ring vs new rings (nearest distance, inner surface)
    bo = D.objects['WING_DeiceBoot_L']; bmw = bo.matrix_world
    BW = np.array([(bmw @ v.co)[:] for v in bo.data.vertices])
    clr = {}
    for t in (1.36, 1.18, 1.02, 0.96):
        k = np.abs(BW[:, 0] - t) < 0.003
        if k.any(): clr[t] = [round(float(min(wing.find_nearest(Vector(p))[3] for p in BW[k])), 4), round(float(max(wing.find_nearest(Vector(p))[3] for p in BW[k])), 4)]
    R['boot_clearance_min_max'] = clr
    # ============================================================ checks
    R['ov_new'] = overlaps(PAIRS, FR)
    worse = []
    for f, row in R['ov_new'].items():
        for k, v in row.items():
            if v > R['ov_old'].get(f, {}).get(k, 0): worse.append((f, k, R['ov_old'].get(f, {}).get(k, 0), v))
    R['ov_worse'] = worse
    OKW = ('WING_DeiceBoot_L|WING_Main', 'WING_DeiceBoot_R|WING_Main', 'CAB_FASeatCushions|CAB_FASeatUnit')   # boot on the skin / cushion on its unit
    blocking = [w for w in worse if w[1] not in OKW]
    if blocking: R['problems'].append('new overlaps: %s' % blocking[:6])
    F1 = fp(); R['changed'] = sorted(k for k in set(F0) | set(F1) if F0.get(k) != F1.get(k))
    allowed = {'CAB_FASeatCushions', 'FUS_DoorFrameMain_L', 'WING_DeiceBoot_L', 'WING_DeiceBoot_R'}
    if set(R['changed']) - allowed: R['problems'].append('other objects changed: %s' % sorted(set(R['changed']) - allowed)[:10])
    if R['problems']: raise RuntimeError(str(R['problems']))
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, copy=True)
    R['out'] = OUT; R['new_md5'] = md5f(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1, default=str); print('FA_R3_DONE', R.get('ok'))
