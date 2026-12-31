# Door-area pass r1 (overnight 2026-11-16, the author: "Any overnight tasks we can do" -> the queue): review copy from main, main never touched.
#   A. FASTEN SEAT BELT symbol r2 (fsb_r2.json, own drawing: two hands closing a belt buckle) replaces the buckle-ring symbol in the lit
#      nodes CAB_FA_INFO_FSB + CAB_PSU_LitFSB_L / LA / LB / LC / LD / R (same objects, material M_OH_LitA, same plane / centre per instance;
#      scaled to the old symbol's width).  Reading direction: FA sign from the aisle (up +z), PSUs from the seat below (up = aft, right = RH).
#   B. Main-door forward stowed rail: S-bend ~4 cm further inboard (entrance pano camera match 2026-11-16: "the pano S-bend kicks further
#      inboard than our 4.5 cm, lower part ~4 cm further in").  Only the forward tube between the pivot (WL 2.30, collar / boss / hinge arm
#      unchanged) and WL 2.75 (upper straight unchanged): extra BL -0.04 on WL 2.42-2.60, smoothstep ramps 2.30-2.42 and 2.60-2.75.
#   C. Cargo door inner liner textured like the cargo lining: DOOR_BaggageLiner_L's liner faces (M_BagDoorLiner) -> new slot
#      M_BagDoorLinerTex (no tex_keep) with UV_TEX into the CAB_CARGO atlas island of the RH wall opposite the door (same STA band, clean
#      liner panel, fitted affine map, shrunk to fit with 8 px margin); o['tex_slots'] = ['M_BagDoorLinerTex'] -> the object joins the
#      CAB_CARGO set in texsets_draft.json (exporter).  Rims / ribs' trims / seal / red tape / grey lugs / sill keep their flat materials.
#   blender -b <main.blend> --python dr_build.py -- <fsb_r2.json> <out.blend> <report.json>
import bpy, bmesh, sys, os, json, math, time, hashlib, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; FSB, OUT, REP = a[0], a[1], a[2]
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
R = {'src': D.filepath, 't0': time.strftime('%H:%M:%S'), 'problems': []}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R['src_md5'] = md5f(D.filepath)
def fp(o):
    if o.type != 'MESH': return (o.type, tuple(round(x, 5) for r in o.matrix_world for x in r))
    me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    return (len(me.vertices), len(me.polygons), hashlib.md5(np.round(co, 5).tobytes()).hexdigest(), tuple(s.material.name if s.material else '' for s in o.material_slots),
            tuple(round(x, 5) for r in o.matrix_world for x in r))
FSB_OBJ = ['CAB_FA_INFO_FSB', 'CAB_PSU_LitFSB_L', 'CAB_PSU_LitFSB_LA', 'CAB_PSU_LitFSB_LB', 'CAB_PSU_LitFSB_LC', 'CAB_PSU_LitFSB_LD', 'CAB_PSU_LitFSB_R']
CHANGED = set(FSB_OBJ) | {'DOOR_MainRailsStowed_L', 'DOOR_BaggageLiner_L', 'CAB_PSU', 'DOOR_Baggage_L', 'CAB_LayA', 'CAB_LayB', 'CAB_LayC', 'CAB_LayD'}
FP0 = {o.name: fp(o) for o in D.objects if o.library is None and o.name not in CHANGED}
def islands(me):
    par = list(range(len(me.vertices)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for p in me.polygons:
        vs = list(p.vertices)
        for v in vs[1:]:
            x, y = f(vs[0]), f(v)
            if x != y: par[x] = y
    g = {}
    for p in me.polygons: g.setdefault(f(p.vertices[0]), []).append(p.index)
    return list(g.values())
# ======================================================================================== A. FSB symbol r2
SYM = json.load(open(FSB)); POLYS = [np.array(p, float) for p in SYM['polys']]
SW = SYM['bbox'][2] - SYM['bbox'][0]
R['fsb'] = {}; INST = {}
for n in FSB_OBJ:
    o = D.objects[n]; me = o.data; M = o.matrix_world; Mi = M.inverted()
    if me.users != 1: R['problems'].append('%s mesh shared (%d users)' % (n, me.users)); continue
    W = np.array([(M @ v.co)[:] for v in me.vertices]); isl = islands(me)
    cen = [W[sorted({v for fi in fl for v in me.polygons[fi].vertices})].mean(0) for fl in isl]
    rings = [k for k, fl in enumerate(isl) if len(fl) >= 40]
    inst = []
    for k in rings:                                                       # an instance = the buckle ring + the islands within 3 cm
        mem = [j for j in range(len(isl)) if np.linalg.norm(cen[j] - cen[k]) < 0.03]
        vi = sorted({v for j in mem for fi in isl[j] for v in me.polygons[fi].vertices}); P = W[vi]
        rv = sorted({v for fi in isl[k] for v in me.polygons[fi].vertices}); Q = W[rv]; c = Q.mean(0)
        u_, s_, vt = np.linalg.svd(Q - c); nrm = vt[2]
        if n == 'CAB_FA_INFO_FSB':
            nrm = nrm if nrm[1] > 0 else -nrm; rt = np.array([-1.0, 0.0, 0.0])
        else:
            nrm = nrm if nrm[2] < 0 else -nrm; rt = np.array([-1.0, 0.0, 0.0])
        rt = rt - nrm * (rt @ nrm); rt /= np.linalg.norm(rt); up = np.cross(nrm, rt)
        wid = float(((P - c) @ rt).max() - ((P - c) @ rt).min())
        inst.append({'c': c, 'n': nrm, 'rt': rt, 'up': up, 'width_old': wid, 'members': len(mem)})
    if len(inst) * 3 != len(isl): R['problems'].append('%s: %d islands but %d instances' % (n, len(isl), len(inst)))
    INST[n] = inst
    bm = bmesh.new(); nf = 0
    for it in inst:
        s = it['width_old'] / SW
        for poly in POLYS:
            vs = [bm.verts.new(Mi @ Vector((it['c'] + it['rt'] * (x * s) + it['up'] * (y * s)).tolist())) for x, y in poly]
            f = bm.faces.new(vs); f.material_index = 0
            f.normal_update()
            if (M.to_3x3() @ f.normal).dot(Vector(it['n'].tolist())) < 0: f.normal_flip()
            nf += 1
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='EAR_CLIP')
    for f in bm.faces:
        f.normal_update()
    me.clear_geometry(); bm.to_mesh(me); bm.free()
    while len(o.material_slots) > 1: o.data.materials.pop(index=len(o.material_slots) - 1)
    for p in me.polygons: p.material_index = 0; p.use_smooth = False
    flips = sum(1 for p in me.polygons for it in inst[:1] if (M.to_3x3() @ p.normal).dot(Vector(it['n'].tolist())) < 0) if n == 'CAB_FA_INFO_FSB' else None
    o['fsb_r2'] = 'door-area pass r1 2026-11-16: FASTEN SEAT BELT symbol r2 (own drawing: two hands closing a belt buckle), same plane / centre / width'
    R['fsb'][n] = {'instances': len(inst), 'faces': len(me.polygons), 'width_old_cm': [round(i['width_old'] * 100, 2) for i in inst][:3],
                   'mat': o.material_slots[0].material.name if o.material_slots else None, 'flipped_faces_fa': flips}
# A2 (r1c/e): the PSUs also carry the symbol UNLIT, printed in M_PSU grey (same shape, a twin of each lit island 0.26 mm behind it; shows
# when the sign is off) - in CAB_PSU and in the layout variants CAB_LayA / B / C / D.  Each twin (ring + 2 bars) gets the r2 drawing.
UNLIT = [n for n in ('CAB_PSU', 'CAB_LayA', 'CAB_LayB', 'CAB_LayC', 'CAB_LayD') if n in D.objects]
CHANGED.update(UNLIT)
ALLI = [it for n in FSB_OBJ if n != 'CAB_FA_INFO_FSB' for it in INST.get(n, [])]
R['fsb_unlit'] = {}
for un in UNLIT:
    o = D.objects[un]; me = o.data; M = o.matrix_world; Mi = M.inverted()
    if me.users != 1: R['problems'].append(un + ' mesh shared'); continue
    W = np.array([(M @ v.co)[:] for v in me.vertices]); isl = islands(me)
    cen = np.array([W[sorted({v for fi in fl for v in me.polygons[fi].vertices})].mean(0) for fl in isl]); nfc = np.array([len(fl) for fl in isl])
    used = set(); kill = set(); adds = []; seen = []
    for it in ALLI:
        if any(np.linalg.norm(it['c'] - c_) < 0.002 for c_ in seen): continue          # LC / LD: same PSU position, one twin per object
        d = cen - it['c']; along = d @ it['n']; inpl = np.linalg.norm(d - np.outer(along, it['n']), axis=1)
        ring = [k for k in range(len(isl)) if nfc[k] == 80 and inpl[k] < 0.002 and abs(along[k]) < 0.003 and k not in used]
        if not ring: continue
        bars = [k for k in range(len(isl)) if nfc[k] == 6 and inpl[k] < 0.03 and abs(along[k]) < 0.003 and k not in used]
        if len(ring) != 1 or len(bars) != 2: R['problems'].append('%s: twin at %s has %d rings / %d bars' % (un, np.round(it['c'], 3).tolist(), len(ring), len(bars))); continue
        seen.append(it['c']); fl = isl[ring[0]]; mi = me.polygons[fl[0]].material_index
        nsum = sum((M.to_3x3() @ me.polygons[fi].normal for fi in fl), Vector()); sgn = 1.0 if nsum.dot(Vector(it['n'].tolist())) >= 0 else -1.0
        off = float(np.mean([(W[v] - it['c']) @ it['n'] for fi in fl for v in me.polygons[fi].vertices]))
        for k in ring + bars: used.add(k); kill.update(isl[k])
        adds.append((it, off, mi, sgn))
    if not adds: R['fsb_unlit'][un] = {'twins': 0}; continue
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in sorted(kill)], context='FACES')
    newf = []
    for it, off, mi, sgn in adds:
        sc_ = it['width_old'] / SW; c0 = it['c'] + it['n'] * off
        for poly in POLYS:
            vs = [bm.verts.new(Mi @ Vector((c0 + it['rt'] * (x * sc_) + it['up'] * (y * sc_)).tolist())) for x, y in poly]
            f = bm.faces.new(vs); f.material_index = mi; f.normal_update()
            if (M.to_3x3() @ f.normal).dot(Vector(it['n'].tolist())) * sgn < 0: f.normal_flip()
            newf.append(f)
    tri = bmesh.ops.triangulate(bm, faces=newf, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    for f in tri['faces']: f.smooth = False
    bm.to_mesh(me); bm.free(); me.update()
    o['fsb_r2'] = 'door-area pass r1e 2026-11-16: the unlit (M_PSU) FASTEN SEAT BELT prints follow the r2 drawing'
    R['fsb_unlit'][un] = {'twins': len(adds), 'faces_removed': len(kill), 'offsets_mm': sorted({round(a_[1] * 1000, 2) for a_ in adds})}
n_lit = sum(1 for it in ALLI); n_un = sum(v.get('twins', 0) for v in R['fsb_unlit'].values())
R['fsb_unlit']['lit_instances'] = n_lit
if n_un < n_lit - 1: R['problems'].append('unlit prints replaced %d for %d lit PSU symbols (LC / LD share one position)' % (n_un, n_lit))
# ======================================================================================== B. forward rail S-bend +4 cm inboard
o = D.objects['DOOR_MainRailsStowed_L']; me = o.data; M = o.matrix_world; Mi = M.inverted()
W = np.array([(M @ v.co)[:] for v in me.vertices]); isl = islands(me)
def mn(p): s_ = o.material_slots[p.material_index].material; return s_.name if s_ else None
tubes = [fl for fl in isl if mn(me.polygons[fl[0]]) == 'M_Chrome']
fwd = min(tubes, key=lambda fl: np.mean([W[v][1] for fi in fl for v in me.polygons[fi].vertices]))
vi = sorted({v for fi in fwd for v in me.polygons[fi].vertices})
E = 0.040; Z0, Z1, Z2, Z3 = 2.30, 2.42, 2.60, 2.75
def ss(t): t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)
def g(z):
    if z <= Z0 or z >= Z3: return 0.0
    if z < Z1: return ss((z - Z0) / (Z1 - Z0))
    if z <= Z2: return 1.0
    return ss((Z3 - z) / (Z3 - Z2))
cen_before = {}
for z0 in (2.33, 2.40, 2.50, 2.58, 2.65, 2.70):
    m = np.abs(W[vi, 2] - z0) < 0.012; cen_before[z0] = round(float(W[vi][m, 0].mean()), 4) if m.any() else None
moved = 0
for v in vi:
    d = g(float(W[v, 2]))
    if d > 0:
        w = W[v].copy(); w[0] -= E * d; me.vertices[v].co = Mi @ Vector(w.tolist()); moved += 1
me.update()
W2 = np.array([(M @ v.co)[:] for v in me.vertices]); cen_after = {}
for z0 in cen_before:
    m = np.abs(W2[vi, 2] - z0) < 0.012; cen_after[z0] = round(float(W2[vi][m, 0].mean()), 4) if m.any() else None
o['rail_r3'] = 'door-area pass r1 2026-11-16: forward stowed rail S-bend 4 cm further inboard (WL 2.42-2.60, ramps 2.30-2.42 / 2.60-2.75; pano camera match)'
R['rail'] = {'verts_moved': moved, 'tube_verts': len(vi), 'bl_before': cen_before, 'bl_after': cen_after}
# clearance of the forward tube vs cabin / door parts through the door's swing (the stowed rails hide at 110 deg ~ frame 82)
NEAR = ['CAB_FACurtain', 'CAB_FASeatCushions', 'CAB_FASeatPan', 'CAB_FASeatUnit', 'CAB_FASeatPanel', 'CAB_FAHandsetCord', 'CAB_Liner',
        'CAB_PictoStrips', 'DOOR_MainStairs_L', 'DOOR_MainStructure_L', 'DOOR_MainFlipStep_L', 'FUS_DoorFrameMain_L', 'FUS_DoorSeals',
        'CAB_MainDoorSill', 'CAB_PartitionFwd_cut', 'CAB_FCD_JambL']
NEAR = [x for x in NEAR if x in D.objects]
STATIC = {}
def obj_bvh(ob, dg):
    ev = ob.evaluated_get(dg); m2 = ev.to_mesh(); MW = ob.matrix_world
    b = BVHTree.FromPolygons([MW @ v.co for v in m2.vertices], [list(p.vertices) for p in m2.polygons], epsilon=0.0); ev.to_mesh_clear(); return b
def moving(ob):                                       # parented to the door (or animated itself): rebuilt per frame
    p = ob
    while p is not None:
        if p.name == 'DOOR_Main_L' or (p.animation_data and p.animation_data.action): return True
        p = p.parent
    return False
def clash(Wv, frames):
    out = {}
    for fr in frames:
        sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get(); Mf = o.matrix_world
        Pw = np.array([(Mf @ (Mi @ Vector(p.tolist())))[:] for p in Wv])   # tube at this frame (its shape from Wv, frame-0 world)
        tb = BVHTree.FromPolygons([Vector(p.tolist()) for p in Pw], [list(me.polygons[fi].vertices) for fi in fwd], epsilon=0.0)
        for nme in NEAR:
            ob = D.objects[nme]
            if moving(ob): ob_b = obj_bvh(ob, dg)
            else:
                if nme not in STATIC: STATIC[nme] = obj_bvh(ob, dg)
                ob_b = STATIC[nme]
            k = len(tb.overlap(ob_b)); dmin = min(ob_b.find_nearest(Vector(p.tolist()))[3] for p in Pw[vi][::4])
            r = out.setdefault(nme, {'overlap_frames': [], 'dmin': 9.0})
            if k: r['overlap_frames'].append(fr)
            r['dmin'] = round(min(r['dmin'], dmin), 4)
    sc.frame_set(0)
    return out
FR = [0, 4, 8, 12, 16, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80]
R['rail_clash_before'] = clash(W, FR); R['rail_clash_after'] = clash(W2, FR)
for k_, r in R['rail_clash_after'].items():
    b = R['rail_clash_before'].get(k_, {'overlap_frames': []})
    new = sorted(set(r['overlap_frames']) - set(b['overlap_frames']))
    if new: R['problems'].append('rail r3 now touches %s at frames %s' % (k_, new))
# ======================================================================================== C. cargo door liner -> CAB_CARGO texture
lo_ = D.objects['DOOR_BaggageLiner_L']; me = lo_.data; M = lo_.matrix_world
src = D.materials['M_BagDoorLiner']; nm = D.materials.get('M_BagDoorLinerTex') or src.copy(); nm.name = 'M_BagDoorLinerTex'
if 'tex_keep' in nm.keys(): del nm['tex_keep']
nm['note'] = 'door-area pass r1: cargo door liner panels in the CAB_CARGO set (UV_TEX -> RH wall lining island)'
slots = [s_.material.name if s_.material else None for s_ in lo_.material_slots]
if 'M_BagDoorLinerTex' not in slots: me.materials.append(nm); slots.append('M_BagDoorLinerTex')
i_old, i_new = slots.index('M_BagDoorLiner'), slots.index('M_BagDoorLinerTex')
faces = [p for p in me.polygons if p.material_index == i_old]
for p in faces: p.material_index = i_new
uvl = me.uv_layers['UV_TEX']
def frame_h(P):                                       # height axis of a near-planar patch: principal axis, pointing up
    c = P.mean(0); u_, s_, vt = np.linalg.svd(P - c); e = vt[0] if abs(vt[0][2]) >= abs(vt[1][2]) else vt[1]
    return c, (e if e[2] > 0 else -e)
# RH wall island opposite the door (BAG_Lining, visible side, STA 15.398-16.17, WL 2.27-3.55)
BL = D.objects['BAG_Lining']; bme = BL.data; buv = bme.uv_layers['UV_TEX']; BM = BL.matrix_world; ts = list(BL.get('tex_slots') or [])
sel = []
for p in bme.polygons:
    if BL.material_slots[p.material_index].material.name not in ts: continue
    c = BM @ p.center; nn = BM.to_3x3() @ p.normal
    if not (c.x < -0.25 and 15.40 < c.y < 16.17 and 2.27 < c.z < 3.55 and nn.dot(Vector((0.845, -0.068, -0.531))) > 0.5): continue
    q = [buv.data[li].uv for li in p.loop_indices]          # r1b: only the island itself (survey: UV box 0.7373-0.8987 x 0.2276-0.5372) -
    if all(0.7353 <= t.x <= 0.9007 and 0.2256 <= t.y <= 0.5392 for t in q): sel.append(p)   # the lower RH wall island shares the window
PV = np.array([(BM @ bme.vertices[v].co)[:] for p in sel for v in p.vertices]); cI, hI = frame_h(PV)
X, U = [], []
for p in sel:
    for li in p.loop_indices:
        w = np.array((BM @ bme.vertices[bme.loops[li].vertex_index].co)[:]); X.append([w[1], (w - cI) @ hI, 1.0]); U.append(buv.data[li].uv[:])
X, U = np.array(X), np.array(U); A, res, *_ = np.linalg.lstsq(X, U, rcond=None)      # (3, 2): [y, h, 1] -> [u, v]
fit_rms = float(np.sqrt(np.mean(np.sum((X @ A - U) ** 2, 1)))) * 2048
uv_lo, uv_hi = U.min(0), U.max(0); uv_c = (uv_lo + uv_hi) / 2
PL = np.array([(M @ me.vertices[v].co)[:] for p in faces for v in p.vertices]); cL, hL = frame_h(PL)
# r1d: the door's own inner skin inside the liner frame (DOOR_Baggage_L, M_BagDoorLiner, 1.7 m2) takes the same map - that object is in the
# FUSELAGE set (livery UVs in UV_TEX), so its liner faces get a SECOND set on UV_TEX2 (as the gear-door insides: o['tex_slots2'],
# exporter TEXSET_MATS 'M_TEX_CAB_CARGO_DOOR' uv UV_TEX2) and o['tex_slots'] keeps FUSELAGE on M_Door / M_DoorEdge only (= today).
dob = D.objects['DOOR_Baggage_L']; dme = dob.data; DM = dob.matrix_world
if dme.users != 1: R['problems'].append('DOOR_Baggage_L mesh shared')
dslots = [s_.material.name if s_.material else None for s_ in dob.material_slots]
if 'M_BagDoorLinerTex' not in dslots: dme.materials.append(nm); dslots.append('M_BagDoorLinerTex')
d_old, d_new = dslots.index('M_BagDoorLiner'), dslots.index('M_BagDoorLinerTex')
dfaces = [p for p in dme.polygons if p.material_index == d_old]
for p in dfaces: p.material_index = d_new
uv2 = dme.uv_layers.get('UV_TEX2') or dme.uv_layers.new(name='UV_TEX2')
def yh(Mx, mesh, fl):
    return np.array([[ (Mx @ mesh.vertices[mesh.loops[li].vertex_index].co)[1], (np.array((Mx @ mesh.vertices[mesh.loops[li].vertex_index].co)[:]) - cL) @ hL] for p in fl for li in p.loop_indices])
YL = yh(M, me, faces); YD = yh(DM, dme, dfaces); YA = np.vstack([YL, YD])
Lc = (YA.min(0) + YA.max(0)) / 2; Lin = A[:2].T                                   # linear part (2 x 2)
relA = (YA - Lc) @ Lin.T; half = (uv_hi - uv_lo) / 2 - 8.0 / 2048
k = float(min(1.0, half[0] / max(np.abs(relA[:, 0]).max(), 1e-9), half[1] / max(np.abs(relA[:, 1]).max(), 1e-9)))
UVL = uv_c + k * ((YL - Lc) @ Lin.T); UVD = uv_c + k * ((YD - Lc) @ Lin.T)
j = 0
for p in faces:
    for li in p.loop_indices: uvl.data[li].uv = tuple(UVL[j]); j += 1
j = 0
for p in dfaces:
    for li in p.loop_indices: uv2.data[li].uv = tuple(UVD[j]); j += 1
dob['tex_slots'] = ['M_Door', 'M_DoorEdge']; dob['tex_slots2'] = ['M_BagDoorLinerTex']
dob['tex_set2_uv'] = 'texture set CAB_CARGO_DOOR (CAB_CARGO maps) on UV_TEX2: inner skin inside the liner frame (door-area pass r1d, dr_build.py)'
R['door_skin'] = {'faces': len(dfaces), 'uv': [np.round(UVD.min(0), 4).tolist(), np.round(UVD.max(0), 4).tolist()]}
if (UVD.min(0) < uv_lo - 1e-6).any() or (UVD.max(0) > uv_hi + 1e-6).any(): R['problems'].append('door skin UVs outside the island box')
lo_['tex_slots'] = ['M_BagDoorLinerTex']; lo_['tex_set_uv'] = 'texture set CAB_CARGO (door-area pass r1: liner panels mapped onto the RH wall island opposite, dr_build.py)'
R['liner'] = {'faces': len(faces), 'island_faces': len(sel), 'island_fit_rms_px': round(fit_rms, 2), 'scale_k': round(k, 3),
              'px_per_m': round(2048 * k * math.sqrt(abs(np.linalg.det(Lin))), 1), 'uv_island': [np.round(uv_lo, 4).tolist(), np.round(uv_hi, 4).tolist()],
              'uv_liner': [np.round(UVL.min(0), 4).tolist(), np.round(UVL.max(0), 4).tolist()], 'liner_extent_m': np.round(YL.max(0) - YL.min(0), 3).tolist()}
if fit_rms > 6: R['problems'].append('RH wall island fit rms %.1f px' % fit_rms)
if (UVL.min(0) < uv_lo - 1e-6).any() or (UVL.max(0) > uv_hi + 1e-6).any(): R['problems'].append('liner UVs outside the island box')
# ======================================================================================== checks + save
FP1 = {o.name: fp(o) for o in D.objects if o.library is None and o.name not in CHANGED}
R['untouched_same'] = FP0 == FP1
if not R['untouched_same']: R['problems'].append('objects outside the change list changed: %s' % sorted(k_ for k_ in FP0 if FP0.get(k_) != FP1.get(k_))[:10])
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, copy=True)
R['out'] = OUT; R['out_md5'] = md5f(OUT); R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(REP, 'w'), indent=1, default=float)
print('DR_BUILD_DONE', R['problems'][:5], flush=True)
