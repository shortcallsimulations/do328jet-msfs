# DO328JET - EXTERIOR mesh audit (ext_audit.py, derived from ck_audit.py)
# DO328JET - cockpit mesh audit (2026-10-29, the author: "the center pedestal edges may need some attention. In the audit I'd also like you
# to find any gaps or errors in the mesh").  Background, READ-ONLY (nothing saved):
#   blender -b <main copy> --factory-startup --python ck_audit.py -- <out dir> [views]
# 1. per-object topology of every interior object (as the exporter sees it: INT_Cabin + INT_Cockpit, evaluated meshes): closed /
#    single-sided (exporter rule: closed + outward volume, or 'single_sided'), boundary / non-manifold edges, inconsistent winding,
#    degenerate triangles, duplicate faces.
# 2. sim-visibility ray grids from the crew eye points: every pixel classified as  1 ok front face | 2 back face of a DOUBLE-sided part
#    (drawn, shading may be off) | 3 back face of a SINGLE-sided part (culled in the sim -> see-through) | 4 exterior skin seen from
#    inside (interior hole) | 5 window glass | 0 nothing hit.  Transparent interior materials are looked through.  For class 3 the ray
#    goes on and records what the sim would show behind it.
# 3. coplanar overlaps (z-fight): triangle centroids of INT_Cockpit parts lying ON another part's triangle (< 0.05 mm, parallel).
import bpy, bmesh, math, json, time, os, sys, re
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [r'C:\dev\do328jet\_stage\audit']
OUT = A[0]; ONLY = A[1].split('+') if len(A) > 1 and A[1] not in ('', 'all', 'zf') else None
ZF_ONLY = len(A) > 1 and A[1] == 'zf'
os.makedirs(OUT, exist_ok=True); T0 = time.time(); R = {'t': {}}
scn = bpy.context.scene; scn.frame_set(0); vl = bpy.context.view_layer; vl.update(); dg = bpy.context.evaluated_depsgraph_get()
EXCL = re.compile(r'^(CUT|BAKE_|REF_|BP_|PrevCam|CmpCam)')
def coll_objs(names):
    out = []
    for n in names:
        c = bpy.data.collections.get(n)
        if c: out += list(c.all_objects)
    return out
def usable(o): return o.type == 'MESH' and not EXCL.match(o.name) and not o.hide_render and len(o.data.polygons) > 0
EXT = {o.name: o for o in coll_objs(['EXT', 'EXT_Details']) if usable(o)}
INT = {o.name: o for o in coll_objs(['INT_Cabin', 'INT_Cockpit']) if usable(o) and o.name not in EXT}
CKPT = {o.name for o in coll_objs(['INT_Cockpit']) if o.name in INT}
GLASS_OVR = {'M_Glass', 'M_LampGlass', 'M_LandingLens', 'M_OH_CoverGlass', 'M_CMP_Glass', 'M_CkGlass', 'M_IN_Glass', 'M_GlassIn', 'M_LensClear', 'M_LensClearTail'}
GLASS_SS = {'M_Glass', 'M_GlassIn', 'M_WSOut_L', 'M_WSOut_R', 'M_WSIn_L', 'M_WSIn_R'}
WINDOW = {'M_Glass', 'M_GlassIn', 'M_WSOut_L', 'M_WSOut_R', 'M_WSIn_L', 'M_WSIn_R'}
INVIS = re.compile(r'Click|Invis|Hidden|Collision|Occluder|EnvOcc', re.I)
# keep exterior parts near the flight deck / forward cabin only (the rays start in the cockpit)
def near(o):
    ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = [min(v[i] for v in ws) for i in range(3)]; hi = [max(v[i] for v in ws) for i in range(3)]
    return lo[1] < 9.0 and hi[1] > 1.0 and lo[2] < 4.2 and hi[2] > 1.2 and lo[0] < 1.8 and hi[0] > -1.8

# ------------------------------------------------------------------ 1. meshes + topology
MATS = []; MATI = {}
def mat_id(m):
    k = m.name if m else '<none>'
    if k not in MATI: MATI[k] = len(MATS); MATS.append(k)
    return MATI[k]
OBJ = []; V_all = []; T_all = []; TOBJ = []; TMAT = []; voff = 0; TOPO = {}
names = sorted(INT) + sorted(EXT)
for n in names:
    o = INT.get(n) or EXT.get(n); oe = o.evaluated_get(dg)
    try: me = oe.to_mesh()
    except Exception: continue
    if me is None or len(me.polygons) == 0: oe.to_mesh_clear(); continue
    me.calc_loop_triangles(); nv = len(me.vertices); nt = len(me.loop_triangles)
    if nt == 0: oe.to_mesh_clear(); continue
    co = np.zeros(nv * 3, np.float64); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world, np.float64); cw = co @ M[:3, :3].T + M[:3, 3]
    tv = np.zeros(nt * 3, np.int64); me.loop_triangles.foreach_get('vertices', tv); tv = tv.reshape(-1, 3)
    tp = np.zeros(nt, np.int64); me.loop_triangles.foreach_get('polygon_index', tp)
    pm = np.zeros(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', pm)
    slots = [mat_id(s.material) for s in o.material_slots] or [mat_id(None)]
    mi = np.array([slots[min(k, len(slots) - 1)] for k in pm[tp]], np.int32) if len(slots) > 1 else np.full(nt, slots[0], np.int32)
    # exporter single-sided rule
    ne = len(me.edges); nl = len(me.loops); le = np.zeros(nl, np.int64); me.loops.foreach_get('edge_index', le)
    cnt = np.bincount(le, minlength=ne)
    closed = bool(ne > 0 and np.all(cnt == 2))
    vol = float(np.einsum('ij,ij->i', co[tv[:, 0]], np.cross(co[tv[:, 1]], co[tv[:, 2]])).sum() / 6.0)
    sided = bool(o.get('single_sided')) or (closed and vol > 0)
    # winding consistency + degenerate + duplicates (bmesh)
    bm = bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table(); inc = 0; inc_pos = []
    for e in bm.edges:
        if len(e.link_loops) == 2:
            l0, l1 = e.link_loops
            if l0.vert == l1.vert: inc += 1; inc_pos.append(tuple(M[:3, :3] @ np.array((e.verts[0].co + e.verts[1].co) / 2) + M[:3, 3]))
    a_ = cw[tv[:, 1]] - cw[tv[:, 0]]; b_ = cw[tv[:, 2]] - cw[tv[:, 0]]; area = 0.5 * np.linalg.norm(np.cross(a_, b_), axis=1)
    keyf = {}
    dup = 0
    for f in bm.faces:
        k = tuple(sorted(v.index for v in f.verts))
        if k in keyf: dup += 1
        else: keyf[k] = 1
    bm.free()
    TOPO[n] = dict(tris=int(nt), closed=closed, vol=round(vol, 6), sided=sided, boundary=int(np.sum(cnt == 1)), nonmanifold=int(np.sum(cnt > 2)),
                   inconsistent=int(inc), inc_pos=[tuple(round(x, 4) for x in p) for p in inc_pos[:6]], degenerate=int(np.sum(area < 1e-10)),
                   dupfaces=int(dup), ext=n in EXT, ckpt=n in CKPT, coll=[c.name for c in o.users_collection][:2])
    oid = len(OBJ); OBJ.append(n)
    V_all.append(cw); T_all.append(tv + voff); TOBJ.append(np.full(nt, oid, np.int32)); TMAT.append(mi); voff += nv
    oe.to_mesh_clear()
V = np.concatenate(V_all); T = np.concatenate(T_all); TO = np.concatenate(TOBJ); TM = np.concatenate(TMAT)
R['n_obj'] = len(OBJ); R['n_tri'] = int(len(T)); R['t']['meshes'] = round(time.time() - T0, 1)
# per-triangle flags
mat_alpha = {}
for k in MATS:
    m = bpy.data.materials.get(k); mat_alpha[k] = (m.diffuse_color[3] if m else 1.0)
MTRANS = np.array([(k in GLASS_OVR or mat_alpha[k] < 0.999) and k not in WINDOW for k in MATS], bool)    # look through
MWIN = np.array([k in WINDOW for k in MATS], bool)
MSS = np.array([(k in GLASS_SS) or (k not in GLASS_OVR and mat_alpha[k] >= 0.999) for k in MATS], bool)
MINV = np.array([bool(INVIS.search(k)) for k in MATS], bool)
OSIDED = np.array([TOPO[n]['sided'] for n in OBJ], bool); OEXT = np.array([TOPO[n]['ext'] for n in OBJ], bool)
OINV = np.array([bool(INVIS.search(n)) or n.endswith('_Lit') for n in OBJ], bool)
bvh = BVHTree.FromPolygons(V.tolist(), T.tolist(), all_triangles=True, epsilon=0.0)
R['t']['bvh'] = round(time.time() - T0, 1)

# ------------------------------------------------------------------ 2. ray grids
VIEWS = {
    'front_qL': (Vector((8.0, -6.0, 4.0)), (0.0, 8.0, 2.5), 50), 'front_qR': (Vector((-8.0, -6.0, 4.0)), (0.0, 8.0, 2.5), 50),
    'side_L':   (Vector((18.0, 11.0, 3.0)), (0.0, 11.0, 2.6), 68), 'side_R': (Vector((-18.0, 11.0, 3.0)), (0.0, 11.0, 2.6), 68),
    'rear_qL':  (Vector((9.0, 31.0, 5.0)), (0.0, 14.0, 3.0), 55), 'rear_qR': (Vector((-9.0, 31.0, 5.0)), (0.0, 14.0, 3.0), 55),
    'top':      (Vector((0.0, 10.5, 26.0)), (0.0, 11.5, 2.0), 60), 'below': (Vector((3.0, 13.0, 0.35)), (0.0, 9.0, 1.6), 80),
    'nose':     (Vector((2.6, -1.6, 2.3)), (0.0, 3.0, 2.0), 50),
    'door_main': (Vector((4.0, 5.2, 2.0)), (1.15, 5.48, 2.45), 40), 'door_svc': (Vector((-4.0, 14.4, 2.0)), (-1.15, 14.1, 2.4), 40),
    'door_bag': (Vector((4.0, 16.3, 1.7)), (1.0, 15.8, 2.3), 40), 'eng_L': (Vector((7.5, 10.0, 2.6)), (3.0, 12.0, 3.4), 45),
    'tail':     (Vector((6.0, 27.0, 6.5)), (0.0, 21.0, 5.0), 50), 'mlg': (Vector((4.0, 10.5, 0.8)), (1.0, 12.5, 1.2), 55),
}
W_, H_ = 1400, 1050
def cam_dirs(eye, tgt, fov):
    d = (Vector(tgt) - eye).normalized(); r = d.cross(Vector((0, 0, 1))).normalized(); u = r.cross(d)
    t = math.tan(math.radians(fov) / 2); xs = (2 * (np.arange(W_) + 0.5) / W_ - 1) * t; ys = (1 - 2 * (np.arange(H_) + 0.5) / H_) * t * H_ / W_
    D = np.array(d)[None, None, :] + xs[None, :, None] * np.array(r)[None, None, :] + ys[:, None, None] * np.array(u)[None, None, :]
    D /= np.linalg.norm(D, axis=2, keepdims=True); return D
TV0 = V[T[:, 0]]; TV1 = V[T[:, 1]]; TV2 = V[T[:, 2]]
TN = np.cross(TV1 - TV0, TV2 - TV0); TN /= np.maximum(np.linalg.norm(TN, axis=1, keepdims=True), 1e-20)
TO_l = TO.tolist(); TM_l = TM.tolist()
SKIP_O = OINV.tolist(); SKIP_M = (MINV | MTRANS).tolist(); WIN_M = MWIN.tolist(); EXT_O = OEXT.tolist(); SID_O = OSIDED.tolist(); SS_M = MSS.tolist()
GLS_M = (MTRANS | MWIN).tolist()
def trace(o, d, depth=0):
    """exterior mode -> (cls, tri, dist, behind): 1 ext front | 2 ext back double-sided | 3 ext back single-sided (culled) |
    4 interior seen WITHOUT glass (skin hole) | 6 interior through glass | 0 nothing"""
    travelled = 0.0; glass = False
    for _ in range(16):
        loc, nrm, idx, dist = bvh.ray_cast(o, d, 80.0)
        if loc is None: return 0, -1, -1.0, 0
        travelled += dist; ob = TO_l[idx]; mt = TM_l[idx]
        if SKIP_O[ob] or (SKIP_M[mt] and not GLS_M[mt]): o = loc + d * 1e-4; travelled += 1e-4; continue
        if GLS_M[mt]: glass = True; o = loc + d * 1e-4; travelled += 1e-4; continue
        if not EXT_O[ob]: return (6 if glass else 4), idx, travelled, 0
        if nrm.dot(d) < 0: return 1, idx, travelled, 0
        if SID_O[ob] and SS_M[mt]:
            if depth == 0:
                c2 = trace(loc + d * 1e-4, d, 1)[0]
                return 3, idx, travelled, c2
            return 3, idx, travelled, 0
        return 2, idx, travelled, 0
    return 0, -1, -1.0, 0
for vn, (eye, tgt, fov) in VIEWS.items():
    if ZF_ONLY or (ONLY and vn not in ONLY): continue
    t1 = time.time(); D = cam_dirs(eye, tgt, fov)
    CLS = np.zeros((H_, W_), np.uint8); TRI = np.full((H_, W_), -1, np.int32); DIST = np.zeros((H_, W_), np.float32); BEH = np.zeros((H_, W_), np.uint8)
    e = Vector(eye)
    for j in range(H_):
        row = [trace(e, Vector(dd)) for dd in D[j].tolist()]
        CLS[j] = [r_[0] for r_ in row]; TRI[j] = [r_[1] for r_ in row]; DIST[j] = [r_[2] for r_ in row]; BEH[j] = [r_[3] for r_ in row]
    np.savez_compressed(os.path.join(OUT, 'ray_%s.npz' % vn), cls=CLS, tri=TRI, dist=DIST, beh=BEH, eye=np.array(eye), tgt=np.array(tgt), fov=fov)
    R['t']['ray_' + vn] = round(time.time() - t1, 1)
    R.setdefault('ray_counts', {})[vn] = {int(k): int(v) for k, v in zip(*np.unique(CLS, return_counts=True))}
    open(os.path.join(OUT, 'progress.txt'), 'w').write(json.dumps(R['t']))

# ------------------------------------------------------------------ 3. coplanar overlaps in the cockpit
t1 = time.time(); ZF = {}; nq = 0; ZFT = []; ZR = 1.0e-3
cent = (TV0 + TV1 + TV2) / 3.0
ck_ids = np.array([i for i, n in enumerate(OBJ) if TOPO[n]['ext'] and not OINV[i]], np.int32)
mask = np.isin(TO, ck_ids) & ~MINV[TM] & ~MTRANS[TM]
area_t = 0.5 * np.linalg.norm(np.cross(TV1 - TV0, TV2 - TV0), axis=1)
def inside_tri(p, k, m=1e-5):
    a, b, c = TV0[k], TV1[k], TV2[k]; v0 = c - a; v1 = b - a; v2 = p - a
    d00 = v0 @ v0; d01 = v0 @ v1; d11 = v1 @ v1; d20 = v2 @ v0; d21 = v2 @ v1; den = d00 * d11 - d01 * d01
    if abs(den) < 1e-24: return False
    u = (d11 * d20 - d01 * d21) / den; v = (d00 * d21 - d01 * d20) / den
    return u > m and v > m and u + v < 1 - m
for k in np.nonzero(mask & (area_t > 2e-8))[0]:
    nq += 1
    for loc, nrm, idx, dist in bvh.find_nearest_range(Vector(cent[k]), ZR):
        if idx == k or MINV[TM[idx]] or MTRANS[TM[idx]] or OINV[TO[idx]]: continue
        dp = float(TN[k] @ TN[idx])
        if abs(dp) < 0.995 or not inside_tri(cent[k], idx): continue
        a_, b_ = OBJ[TO[k]], OBJ[TO[idx]]; key = '%s|%s|%s' % (a_, b_, 'same' if dp > 0 else 'opp')
        z = ZF.setdefault(key, [0, 0.0, None]); z[0] += 1; z[1] += float(area_t[k]); z[2] = z[2] or [round(float(x), 4) for x in cent[k]]
        ZFT.append((int(k), int(idx), 1 if dp > 0 else -1, float(dist)))
        break
R['zfight'] = {k: [v[0], round(v[1] * 1e4, 2), v[2]] for k, v in sorted(ZF.items(), key=lambda kv: -kv[1][1])}   # [tris, cm2, at]
R['t']['zfight'] = round(time.time() - t1, 1); R['zf_queries'] = nq
np.save(os.path.join(OUT, 'zf_tris.npy'), np.array(ZFT, np.float64).reshape(-1, 4))
# ------------------------------------------------------------------ out
if not ZF_ONLY: np.savez_compressed(os.path.join(OUT, 'tris.npz'), V=V.astype(np.float32), T=T.astype(np.int32), TO=TO, TM=TM)
if not ZF_ONLY: json.dump(dict(R=R, OBJ=OBJ, MATS=MATS, TOPO=TOPO, MSS=MSS.tolist(), MTRANS=MTRANS.tolist(), MWIN=MWIN.tolist(), MINV=MINV.tolist(),
               OINV=OINV.tolist(), views={k: [list(v[0]), list(v[1]), v[2]] for k, v in VIEWS.items()}, W=W_, H=H_),
          open(os.path.join(OUT, 'audit.json'), 'w'), indent=0)
R['t']['total'] = round(time.time() - T0, 1)
open(os.path.join(OUT, 'audit_done.txt'), 'w').write(json.dumps(R['t']))
print('AUDIT_DONE', json.dumps(R['t']))
