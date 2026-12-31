# Pillar r7e (2026-10-21): r7d + RH side wall mirrored + control-column floor boots (swd_build_r7); apply_bg mode (+ pst_apply.py).
# Pillar r7d review build (2026-10-21): r7c + sill to the window's aft corner (rounded end, 4th vent), dark recessed-look grilles,
# straight glass edge through the forward corner (no block aft of the post), tuck behind the panel's top return (no teeth), liner /
# window-reveal clean-up by the sill zone (no liner wedges through the sill top, no holes forward of the post), GS closeout only cut
# where the new foot is, post-seam normals taken from the A-post, tiller grip fuller to the nose.
# Pillar r7 review build (2026-10-21).  the author: "Re: the open pillar, would like to make it as accurate as possible even if it means a
# remodel" + "The tiller and light can use another pass".
#  1. side wall r7 (swd_build_r7.py): r6 + heights corrected (the TMJ photo camera read ~27 % high above the console top; UHQ / blue /
#     lg / capt agree), panel top under the new sill, tiller r7 body, molded console-light fin.
#  2. window sill + A-post foot (LH, mirrored RH): one smooth solid from the cloud SDF / marching cubes (sill_L.npz), decimated; the
#     post column below S_CUT is replaced by it (clean bisect); old faces inside it removed; vents / glass lip / screw cap.
#  3. mic holder + hand mic + cord moved under the post foot (UHQ: holder on the wall right below the sill).
#   blender -b <main.blend> --python pst_build.py -- review <out_dir>
import bpy, bmesh, sys, os, json, math, time, traceback, hashlib
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
PST = r"C:\dev\do328jet\blender\tools\ck\pst"; R7 = os.path.join(PST, 'r7d')
G = {'MODE': 'lib', '__name__': 'swd_r7'}
exec(compile(open(os.path.join(PST, 'swd_build_r7.py'), encoding='utf-8').read(), 'swd_build_r7.py', 'exec'), G)
R = G['R']; D = bpy.data; TAG = 'pst_r7'
T00 = time.time()
def LOG(*a): print('PST %6.1f' % (time.time() - T00), *a, flush=True)
SJ = json.load(open(os.path.join(R7, 'sill_L.json'))); PRM = SJ['prm']; S_CUT = PRM['S_CUT']; TMIN, TMAX = SJ['col_t']; Y_END = PRM['Y_END']
SPT = json.load(open(os.path.join(R7, 'sill_profile_L.json'))); SPR = np.array(SPT['rows'])
def prof(y, col): return float(np.interp(y, SPR[:, 0], SPR[:, SPT['cols'].index(col)]))
# post frame (apost/aframe.py)
P0 = Vector((0.7195, 3.6605, 3.10)); DD = (Vector((0.668, 3.7225, 3.20)) - P0).normalized()
UU = Vector((0.065, 0.061, 0.0)); UU = (UU - DD * UU.dot(DD)).normalized(); WW = DD.cross(UU).normalized()
if WW.x > 0: WW = -WW
def to_a(P):                                       # P (N,3) LH coords -> (s, t, w)
    Q = P - np.array(P0); return np.stack([Q @ np.array(DD), Q @ np.array(UU), Q @ np.array(WW)], 1)
SD = np.load(os.path.join(R7, 'sdf_L.npz')); SG = SD['S']; SO = np.array([float(SD['x0']), float(SD['y0']), float(SD['z0'])]); SH = float(SD['h'])
def sdf(P):                                        # trilinear sample of the coarse SDF (LH coords); +1 outside the grid
    q = (P - SO) / SH; i = np.floor(q).astype(int); f = q - i; out = np.full(len(P), 1.0)
    ok = (i >= 0).all(1) & (i < np.array(SG.shape) - 1).all(1); ii = i[ok]; ff = f[ok]; c = np.zeros(len(ii))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (ff[:, 0] if dx else 1 - ff[:, 0]) * (ff[:, 1] if dy else 1 - ff[:, 1]) * (ff[:, 2] if dz else 1 - ff[:, 2])
                c += w * SG[ii[:, 0] + dx, ii[:, 1] + dy, ii[:, 2] + dz]
    out[ok] = c; return out
def mats_on(me, names):
    for m in names: me.materials.append(D.materials.get(m))
def coll(name):
    o = D.objects.get(name); return o.users_collection[0] if o and o.users_collection else D.collections['INT_Cockpit']
def new_obj(name, me, c):
    o = D.objects.get(name)
    if o: D.objects.remove(o, do_unlink=True)
    o = D.objects.new(name, me); c.objects.link(o); o[TAG] = True; me.name = name; return o
def swap_data(o, new, suffix='_pre_pst'):
    me = o.data; nm = me.name; me.name = nm + suffix; me.use_fake_user = True; o.data = new; new.name = nm; o[TAG] = True
def face_centres(o):
    me = o.data; Mw = np.array(o.matrix_world); n = len(me.polygons); c = np.empty(n * 3); me.polygons.foreach_get('center', c)
    c = c.reshape(-1, 3); return c @ Mw[:3, :3].T + Mw[:3, 3]
def kill_faces(name, fn, label):
    o = D.objects.get(name)
    if o is None: R['warn'].append('missing ' + name); return 0
    C = face_centres(o); kill = fn(C)
    if not kill.any(): R['pst']['clean'][label] = 0; return 0
    new = o.data.copy(); bm = bmesh.new(); bm.from_mesh(new); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f, k in zip(bm.faces, kill) if k], context='FACES'); bm.to_mesh(new); bm.free()
    swap_data(o, new); R['pst']['clean'][label] = int(kill.sum()); return int(kill.sum())
def kill_faces_v(name, side, fn, label):
    """r7d: delete faces by a test on their (LH-mirrored) vertex positions P (k,3) and centre c"""
    o = D.objects.get(name)
    if o is None: R['warn'].append('missing ' + name); return 0
    me = o.data; Mw = np.array(o.matrix_world); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3) @ Mw[:3, :3].T + Mw[:3, 3]; co[:, 0] *= side
    kill = np.array([bool(fn(co[list(p.vertices)], co[list(p.vertices)].mean(0))) for p in me.polygons])
    R['pst']['clean'][label] = int(kill.sum())
    if not kill.any(): return 0
    new = me.copy(); bm = bmesh.new(); bm.from_mesh(new); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f, k in zip(bm.faces, kill) if k], context='FACES'); bm.to_mesh(new); bm.free()
    swap_data(o, new); return int(kill.sum())
def bisect_obj(o, pw, nw, clear_inner):
    """bisect o's mesh by the world plane (pw, nw); clear_inner removes the side behind nw"""
    Mi = o.matrix_world.inverted(); po = Mi @ pw; no = ((Mi @ (pw + nw)) - po).normalized()
    new = o.data.copy(); bm = bmesh.new(); bm.from_mesh(new)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=po, plane_no=no, clear_inner=clear_inner)
    bm.to_mesh(new); bm.free(); swap_data(o, new)

def np_mesh(name, V, F, side):
    V = V.astype(float).copy(); F2 = []
    for f in F:
        q = []
        for i in f:
            if int(i) >= 0 and int(i) not in q: q.append(int(i))
        if len(q) >= 3: F2.append(q)
    F = F2
    if side < 0: V[:, 0] *= -1; F = [f[::-1] for f in F]
    me = D.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update(); return me
def decimate(o, ratio, vgroup=None):
    m = o.modifiers.new('dec', 'DECIMATE'); m.decimate_type = 'COLLAPSE'; m.ratio = ratio
    if vgroup: m.vertex_group = vgroup
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); new = bpy.data.meshes.new_from_object(oe)
    o.modifiers.remove(m); old = o.data; o.data = new; D.meshes.remove(old); return new
def finish_shading(me, sharp=75):
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(sharp))
    uv = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        n = p.normal; ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = ((co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y))
def build_sill(side):
    """r7b: explicit sweep (aft of Y_SEAM) + A-post foot (fine MC, smoothed; interior decimated, seams kept) joined in one object"""
    sfx = '_L' if side > 0 else '_R'; nm = 'CKPT_WinSill' + sfx; c = coll('CKPT_WFSideWin' + sfx)
    fd = np.load(os.path.join(R7, 'foot_L.npz')); fo = new_obj('PST_Foot_tmp' + sfx, np_mesh('PST_Foot', fd['V'], fd['F'], side), c)
    n0 = len(fo.data.polygons); LOG('foot mesh', n0)
    # protect every boundary vertex (seams + glass line): decimate only interior vertices
    bm = bmesh.new(); bm.from_mesh(fo.data); interior = [v.index for v in bm.verts if not v.is_boundary]; bm.free()
    vg = fo.vertex_groups.new(name='interior'); vg.add(interior, 1.0, 'REPLACE')
    LOG('vgroup', len(interior)); decimate(fo, 0.30, 'interior'); LOG('decimated', len(fo.data.polygons))
    sd = np.load(os.path.join(R7, 'sweep_L.npz')); so = np_mesh('PST_Sweep', sd['V'], sd['F'], side)
    bm = bmesh.new(); bm.from_mesh(fo.data); bm.from_mesh(so); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)
    me = D.meshes.new(nm); bm.to_mesh(me); bm.free(); D.meshes.remove(so)
    fme = fo.data; D.objects.remove(fo, do_unlink=True); D.meshes.remove(fme)
    o = new_obj(nm, me, c)
    LOG('joined', len(me.polygons)); mats_on(o.data, ['M_CkLiner']); finish_shading(o.data); LOG('shaded')
    o['detail'] = ('Window sill + A-post foot r7d (pst): deep sloped sill under the side window, post to the window aft corner (STA %.3f, '
                   'rounded end; explicit sweep: glass edge 1.6 cm above the glass bottom, nose 2.2 cm over the crease, crease = glass bottom - 6.4 cm, '
                   'max 2.775)' % Y_END + (', the post column below S %.2f blended in '
                   'with a 26 mm fillet (SDF / marching cubes, smoothed, seams on the old post cut ring and the sweep); photos UHQ / blue / capt / lg / '
                   'HQ / Sheepskin' % S_CUT))
    R['pst']['sill' + sfx] = {'foot_mc_faces': n0, 'faces': len(o.data.polygons)}
    return o
def build_deco(side):
    sfx = '_L' if side > 0 else '_R'
    d = np.load(os.path.join(R7, 'deco_L.npz')); M = d['M']
    me = np_mesh('PST_Deco', d['V'], d['F'], side); me.polygons.foreach_set('material_index', [int(m) for m in M])
    vm = 'M_OH_Grille' if D.materials.get('M_OH_Grille') else 'M_GripDark'          # r7d: dark grille mesh (was the brown gasper surround)
    mats_on(me, ['M_CkLiner', vm]); finish_shading(me, 60)
    o = new_obj('CKPT_WinSillDeco' + sfx, me, coll('CKPT_WFSideWin' + sfx))
    # screw cap (dome r 5.5 mm) on the post foot: mean of the UHQ / blue hits
    dj = json.load(open(os.path.join(R7, 'deco_L.json'))); hs = [v for v in dj['cap'].values() if v]
    c = Vector(np.mean([h[0] for h in hs], 0)); n = Vector(np.mean([h[1] for h in hs], 0)).normalized()
    if side < 0: c.x *= -1; n.x *= -1
    mb = G['MB'](); u = n.orthogonal().normalized(); w = n.cross(u); seg = 20
    prof = [(0.0055, 0.0), (0.0055, 0.0006), (0.0048, 0.0013), (0.0034, 0.0019), (0.0018, 0.0022), (0.0, 0.0023)]
    rings = [[mb.v(c - n * 0.0003 + (u * math.cos(2 * math.pi * k / seg) + w * math.sin(2 * math.pi * k / seg)) * r + n * h) for k in range(seg)] for (r, h) in prof]
    for i in range(len(rings) - 1): G['loft'](mb, rings[i], rings[i + 1], 0, lambda cc: (cc - c) + n * 0.2)
    cm = G['build_mesh']('PST_Cap', mb, ['M_CkLiner'], sharp=60)
    new_obj('CKPT_PostFootCap' + sfx, cm, coll('CKPT_WFSideWin' + sfx))
    R['pst']['deco' + sfx] = {'faces': len(me.polygons), 'vent_mat': vm, 'cap': [round(v, 4) for v in c]}
def clean(side):
    sfx = '_L' if side > 0 else '_R'; sg = side
    def mirror(C): C = C.copy(); C[:, 0] *= sg; return C
    def inside(C, thr=-0.0015): return sdf(mirror(C)) < thr
    # A-post: clean bisect at S_CUT, everything below goes (the new foot replaces it)
    o = D.objects['CKPT_APost' + sfx]; pw = P0 + DD * S_CUT; nw = DD.copy()
    if side < 0: pw.x *= -1; nw.x *= -1
    n0 = len(o.data.polygons); bisect_obj(o, pw, nw, True); R['pst']['clean']['APost' + sfx] = n0 - len(o.data.polygons)
    w = D.objects.get('CKPT_WFAPost' + sfx)
    if w: w.hide_render = True; w.hide_set(True); w['pst_retired'] = True; R['pst']['clean']['WFAPost' + sfx] = 'hidden'
    def slab(C):
        A = to_a(mirror(C)); return (A[:, 0] < S_CUT + 0.02) & (A[:, 1] > -0.105) & (A[:, 1] < 0.06)
    kill_faces_v('CKPT_GSCloseout' + sfx, side, lambda P, c: (sdf(P) < -0.001).all(), 'GSCloseout' + sfx)   # r7d: only what the new foot swallows
    def under_glass_line(C):
        y = C[:, 1]; zg = np.interp(y, SPR[:, 0], SPR[:, 6]); return (y > 3.50) & (y < Y_END - 0.004) & (C[:, 2] < zg + 0.004)   # r7d: aft reveal kept
    def reveal(P, c):                                  # r7d: under the glass line, or reaching down through the new sill top, or inside it
        y = c[1]
        if (sdf(P) < -0.001).all(): return True
        if not (3.50 < y < Y_END - 0.004): return False
        zg = prof(y, 'zg'); return c[2] < zg + 0.004 or (P[:, 2].min() < zg - 0.002 and c[2] < zg + 0.025)
    kill_faces_v('CKPT_WFSideWin' + sfx, side, reveal, 'WFSideWin' + sfx)
    kill_faces_v('CKPT_WFSideWinSeal' + sfx, side, reveal, 'WFSideWinSeal' + sfx)
    for n in ('CKPT_SidePanel' + sfx, 'CKPT_StowDoor' + sfx, 'CKPT_CupHolder' + sfx):
        kill_faces(n, lambda C: inside(C, -0.003), n.replace('CKPT_', ''))
def clean_liner():
    """r7d: remove liner faces (a) wholly inside the new solid, or (b) in the sill zone under the old window reveal (between the crease and
    just above the glass edge, outboard of the nose, inside the side-glass STA range) - no partial cuts where the liner stays visible"""
    o = D.objects['CKPT_Liner']; me = o.data; Mw = np.array(o.matrix_world)
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ Mw[:3, :3].T + Mw[:3, 3]
    kill = np.zeros(len(me.polygons), bool); C = face_centres(o)
    for i, p in enumerate(me.polygons):
        side = 1 if C[i, 0] > 0 else -1; P = co[list(p.vertices)].copy(); P[:, 0] *= side; c = C[i].copy(); c[0] *= side
        if (sdf(P) < -0.001).all(): kill[i] = True; continue
        # r7d: the liner's window-edge strip is long n-gons (STA 3.5 .. 4.4): any corner in the sill zone and nothing above the glass
        # edge band -> it is all under the sill / post foot / aft reveal
        if P[:, 1].max() < 4.45 and P[:, 1].min() > 3.45 and all(v[2] < prof(v[1], 'zg') + 0.03 for v in P):
            for v in P:                                # r7d: any corner in the sill zone (big liner triangles poked through the sill top)
                y = v[1]
                if 3.545 <= y <= Y_END - 0.005 and prof(y, 'zc') - 0.002 < v[2] < prof(y, 'zg') + 0.012 and v[0] > prof(y, 'xn') - 0.002:
                    kill[i] = True; break
    if not kill.any(): R['pst']['clean']['Liner'] = 0; return
    new = me.copy(); bm = bmesh.new(); bm.from_mesh(new); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f, k in zip(bm.faces, kill) if k], context='FACES'); bm.to_mesh(new); bm.free()
    swap_data(o, new); R['pst']['clean']['Liner'] = int(kill.sum())
def seam_normals(side):
    """r7d: within 2 cm under the post cut ring, blend the foot's corner normals into the A-post's (smooth) vertex normals, so the
    shading runs on across the seam; everything else keeps its own normals (sharp edges intact)"""
    from mathutils.kdtree import KDTree
    sfx = '_L' if side > 0 else '_R'; o = D.objects.get('CKPT_WinSill' + sfx); ap = D.objects.get('CKPT_APost' + sfx)
    if o is None or ap is None: return
    me = o.data; Mw = np.array(o.matrix_world); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    P = co.reshape(-1, 3) @ Mw[:3, :3].T + Mw[:3, 3]; PL = P.copy(); PL[:, 0] *= side; A = to_a(PL)
    inpost = (A[:, 1] > TMIN - 0.012) & (A[:, 1] < TMAX + 0.012) & (A[:, 2] > PRM.get('FOOT_W', -0.03)) & (A[:, 0] <= S_CUT + 0.002)
    w = np.clip(1.0 - (S_CUT - A[:, 0]) / 0.020, 0.0, 1.0) * inpost
    if not (w > 0.001).any(): R['pst']['seam' + sfx] = 0; return
    am = ap.data; Ma = ap.matrix_world; Rn = Ma.to_3x3().inverted().transposed()
    kd = KDTree(len(am.vertices)); AV = []
    for i, v in enumerate(am.vertices): wv = Ma @ v.co; kd.insert(wv, i); AV.append((Rn @ v.normal).normalized())
    kd.balance()
    lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv)
    ln = np.array([tuple(c.vector) for c in me.corner_normals]); out = ln.copy(); Rw = np.array(o.matrix_world.to_3x3().inverted())
    for li in np.where(w[lv] > 0.001)[0]:
        vi = lv[li]; _, j, _ = kd.find(Vector(P[vi])); nw = np.array(AV[j]) @ Rw.T     # A-post normal (world) -> sill object space
        n = (1 - w[vi]) * ln[li] + w[vi] * nw; out[li] = n / max(np.linalg.norm(n), 1e-9)
    me.normals_split_custom_set([tuple(n) for n in out]); R['pst']['seam' + sfx] = int((w > 0.001).sum())
def move_mic(side):
    sfx = '_L' if side > 0 else '_R'; h = D.objects.get('CKPT_MicHolder' + sfx)
    if h is None: return
    b0, b1 = G['world_bbox'](h); yc = (b0.y + b1.y) / 2
    dz = (prof(yc, 'zc') - 0.004) - b1.z
    names = ['CKPT_MicHolder' + sfx, 'CKPT_HandMic' + sfx, 'CKPT_MicCord' + sfx]
    G['move_objs'](names, Matrix.Translation((0, 0.025, dz))); R['pst']['mic_dz' + sfx] = round(dz, 4)   # r7d: 25 mm aft, clear of the flared post foot
def report():
    dg = bpy.context.evaluated_depsgraph_get()
    def tree(names):
        V, F = [], []
        for n in names:
            o = D.objects.get(n)
            if o is None or o.hide_render: continue
            oe = o.evaluated_get(dg); me = oe.to_mesh(); off = len(V)
            V += [oe.matrix_world @ v.co for v in me.vertices]; F += [tuple(i + off for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
        return (BVHTree.FromPolygons(V, F) if F else None), V
    out = {}
    for sfx in ('_L', '_R'):
        st, _ = tree(['CKPT_WinSill' + sfx])
        for n in ('CKPT_MicHolder', 'CKPT_HandMic', 'CKPT_StowDoor', 'CKPT_SidePanel', 'CKPT_APost', 'CKPT_GSCloseout', 'CKPT_CupHolder', 'CKPT_ConsKnob_L_Base' if sfx == '_L' else 'CKPT_ConsKnob_R_Base'):
            nn = n if n.endswith(('_Base',)) else n + sfx
            t, V = tree([nn])
            if t is None or st is None: continue
            dmin = 9.0
            for v in V[::max(1, len(V) // 500)]:
                hh = st.find_nearest(v)
                if hh[0] is not None: dmin = min(dmin, hh[3])
            out[nn] = {'overlap_pairs': len(t.overlap(st)), 'min_mm': round(dmin * 1000, 1)}
    R['pst']['clearance'] = out
def run():
    T0 = time.time(); R['pst'] = {'clean': {}}
    G['run_all'](); LOG('swd run_all')            # side wall r7 (LH)
    for side in (1, -1):
        build_sill(side); LOG('sill', side); build_deco(side); LOG('deco', side); clean(side); LOG('clean', side); move_mic(side)
        try: seam_normals(side); LOG('seam normals', side)
        except Exception: R['warn'].append('seam normals: ' + traceback.format_exc()[-300:])
    clean_liner(); LOG('liner'); report(); LOG('report'); R['pst']['sec'] = round(time.time() - T0, 1)
MODE = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else globals().get('PMODE')
def _md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
if MODE == 'apply_bg':
    # r7e apply, step 1 (background, on the main file as it is on disk): the same build as the review, saved as a NEW file next to the main
    # file (same folder -> relative image paths unchanged).  Step 2 (pst_apply.py, live UI) backs the main file up, swaps this file in and
    # reloads it.  blender -b <main.blend> --python pst_build.py -- apply_bg <new.blend>
    NEW = sys.argv[sys.argv.index('--') + 2]
    try:
        if os.path.normcase(os.path.dirname(NEW)) != os.path.normcase(os.path.dirname(D.filepath)): raise RuntimeError('new file must sit next to the main file')
        R['base_md5'] = _md5(D.filepath); bpy.context.scene.frame_set(0)
        fake0 = {m.as_pointer() for m in D.meshes if m.use_fake_user}
        run(); R['ok'] = True
        # the replaced meshes (renamed *_pre_pst / *_pre_swd, kept by a fake user for the review file) are not carried into the main
        # file: the backup next to it holds the whole old state.  Only the ones this run created; older fake users stay as they were.
        drop = [m for m in D.meshes if m.use_fake_user and m.as_pointer() not in fake0 and ('_pre_pst' in m.name or '_pre_swd' in m.name)]
        for m in drop: m.use_fake_user = False
        R['dropped_old_meshes'] = len(drop)
        bpy.context.preferences.filepaths.save_version = 0             # background session only: no .blend1 next to the new file
        bpy.ops.wm.save_as_mainfile(filepath=NEW); R['new_md5'] = _md5(NEW)
    except Exception:
        R['err'] = traceback.format_exc()[-4000:]
    json.dump(R, open(NEW + '.json', 'w'), indent=1, default=str); print('PST_APPLY_BG_DONE', R.get('ok'), R.get('err', '')[-400:])
if MODE == 'review':
    OUTD = sys.argv[sys.argv.index('--') + 2]; os.makedirs(OUTD, exist_ok=True)
    try:
        bpy.context.scene.frame_set(0); run(); R['ok'] = True
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTD, 'DO328JET_review_pst.blend'), copy=True)
    except Exception:
        R['err'] = traceback.format_exc()[-4000:]
    json.dump(R, open(os.path.join(OUTD, 'pst_review.json'), 'w'), indent=1, default=str); print('PST_REVIEW_DONE', R.get('ok'), R.get('err', '')[-400:])
