# DO328JET mesh-health P3 (2026-11-24; the author: "You can go for P1-P4 for now" + "Skip cockpit for now"): fewer triangles, same look.
#   A  lossless: coplanar faces merged (limited dissolve, 0.5 / 0.2 / 0.05 deg; material, UV seam, sharp and seam borders kept) on exterior +
#      cabin parts.  Accepted per object only if every removed vertex lies <= 0.05 mm from the new surface AND its texture coordinate is
#      reproduced to <= 1e-4 (0.4 px on a 4K map) by the new faces - otherwise the next smaller angle, else untouched.
#      Out of scope: cockpit (CKPT_ / OH_ / GS_ / PED_, waits for the artist's model), GSE (textured today), glass (ice effects), the wing and
#      everything skinned to the wing flex / boots (WING_, LIGHT_WingTip_, BAY_RefuelAdapter_, EMP_DeiceBoot_), inlet lips (ice), the signed-off
#      door rigs + main door frame (DOOR_Main*, HATCH_*, FUS_Door*), objects with modifiers / shape keys / custom normals / colour attributes.
#   B  lossy, small parts with far more triangles than they need (collapse decimation): handset coil cord 0.40, NLG downlock springs 0.50,
#      window screws 0.50; cabin seat cushions (leather only, vertex-group limited) 0.55 / 0.70 / 0.85, accepted only within 3 mm
#      both ways (original verts -> new surface, new verts -> original surface), else left alone.
#   blender -b <src.blend> --python mhfix_p3.py -- <main.blend> <out.blend>
import bpy, bmesh, sys, json, time, hashlib, traceback, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils import geometry as mg
a = sys.argv[sys.argv.index('--') + 1:]; MAINF, OUT = a[0], a[1]
D = bpy.data; sc = bpy.context.scene
R = {'src': D.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': [], 'A': {}, 'B': {}}
SKIP = ('CKPT_', 'OH_', 'GS_', 'PED_', 'GSE_', 'BAKE_', 'CUT', 'GLASS_', 'WING_', 'LIGHT_WingTip_', 'BAY_RefuelAdapter_', 'EMP_DeiceBoot_',
        'NAC_Inlet', 'DOOR_Main', 'HATCH_', 'FUS_Door')
TOL_D = 0.05e-3; TOL_UV = 1e-4; ANGLES = (0.5, 0.2, 0.05)
LOSSY = {'CAB_FAHandsetCord': 0.40, 'NLG_DownlockSprings': 0.50, 'FUS_WinScrews_L': 0.50, 'FUS_WinScrews_R': 0.50}
SEATS = ('ME_SeatSingle', 'ME_SeatSingle_L11', 'ME_SeatDouble', 'ME_SeatDouble_LH', 'ME_SeatSingleBox')
SEAT_RATIOS = (0.55, 0.7, 0.85); SEAT_TOL = 0.003; SEAT_MATS = ('M_SeatLeather',)   # accepted only within 3 mm both ways
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def tris_of(me): return sum(len(p.vertices) - 2 for p in me.polygons)
def try_dissolve(me, mw, ang):
    """limited dissolve on a bmesh copy; returns (bm, report) if every removed vertex is reproduced, else (None, report)"""
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    oi = bm.verts.layers.int.new('mh_oi')
    uvls = list(bm.loops.layers.uv.values())
    P0 = {}; UV0 = {}
    for i, v in enumerate(bm.verts):
        v[oi] = i; P0[i] = mw @ v.co
        if uvls and v.link_loops: UV0[i] = [[tuple(l[L].uv) for L in uvls] for l in v.link_loops]   # every corner (seam verts have several)
    t0 = sum(len(f.verts) - 2 for f in bm.faces)
    # the UV delimit only looks at one UV map: mark every edge that is a seam in ANY map as a seam (restored afterwards)
    es = bm.edges.layers.int.new('mh_seam')
    for e in bm.edges:
        e[es] = 1 if e.seam else 0
        if e.seam or len(e.link_loops) != 2: continue
        l1, l2 = e.link_loops; a1, b1 = l1, l1.link_loop_next; a2, b2 = l2.link_loop_next, l2     # same verts, opposite runs
        for L in uvls:
            if (a1[L].uv - a2[L].uv).length > 1e-6 or (b1[L].uv - b2[L].uv).length > 1e-6: e.seam = True; break
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(ang), use_dissolve_boundaries=False, verts=bm.verts[:], edges=bm.edges[:],
                             delimit={'MATERIAL', 'SEAM', 'SHARP', 'UV'})
    for e in bm.edges: e.seam = bool(e[es])
    bm.edges.layers.int.remove(es)
    t1 = sum(len(f.verts) - 2 for f in bm.faces)
    rep = {'angle': ang, 'tris': [t0, t1]}
    if t1 >= t0: bm.free(); rep['gain'] = 0; return None, rep
    kept = {v[oi] for v in bm.verts}; removed = [i for i in P0 if i not in kept]
    bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    Wv = [mw @ v.co for v in bm.verts]
    bvh = BVHTree.FromPolygons(Wv, [[v.index for v in f.verts] for f in bm.faces])
    lt = {}
    for tri in bm.calc_loop_triangles(): lt.setdefault(tri[0].face.index, []).append(tri)
    dmax = 0.0; uvmax = 0.0
    for i in removed:
        p = P0[i]; loc, nrm, fi, d = bvh.find_nearest(p)
        if loc is None: dmax = 1.0; break
        dmax = max(dmax, d)
        if dmax > TOL_D: break
        if uvls and i in UV0:
            best = None
            for tri in lt.get(fi, []):
                A_, B_, C_ = (Wv[l.vert.index] for l in tri)
                q = mg.closest_point_on_tri(p, A_, B_, C_); e = (q - p).length
                if best is None or e < best[0]: best = (e, tri, A_, B_, C_)
            if best is None: uvmax = 1.0; break
            _, tri, A_, B_, C_ = best
            for k, L in enumerate(uvls):
                ua, ub, uc = (Vector((l[L].uv.x, l[L].uv.y, 0.0)) for l in tri)
                u = mg.barycentric_transform(p, A_, B_, C_, ua, ub, uc)
                uvmax = max(uvmax, min(max(abs(u.x - c[k][0]), abs(u.y - c[k][1])) for c in UV0[i]))
            if uvmax > TOL_UV: break
    rep.update({'removed_verts': len(removed), 'dev_mm': round(dmax * 1000, 4), 'uv_err': round(uvmax, 6)})
    if dmax > TOL_D or uvmax > TOL_UV: bm.free(); return None, rep
    bm.verts.layers.int.remove(oi); return bm, rep
try:
    R['src_md5'] = md5f(D.filepath); R['base_md5'] = md5f(MAINF)
    sc.frame_set(0)
    # ---------------------------------------------------------------- A lossless planar merge
    done = set(); tot = [0, 0]
    for o in sorted(D.objects, key=lambda x: x.name):
        if o.type != 'MESH' or o.hide_render or o.name.startswith(SKIP): continue
        me = o.data
        if me.name in done or o.modifiers or me.shape_keys or me.has_custom_normals or len(me.color_attributes): continue
        users = [x.name for x in D.objects if x.data == me]
        if any(u.startswith(SKIP) for u in users): continue
        done.add(me.name); nt = tris_of(me)
        if nt < 1000 or me.name in SEATS or o.name in LOSSY: continue
        tries = []
        for ang in ANGLES:
            bm, rep = try_dissolve(me, o.matrix_world, ang); tries.append(rep)
            if bm is not None:
                bm.to_mesh(me); me.update(); bm.free(); break
        nt2 = tris_of(me)
        if nt2 < nt:
            tot[0] += nt; tot[1] += nt2
            for u in users: D.objects[u]['mhfix_p3'] = 'coplanar faces merged (limited dissolve %.2f deg, <= 0.05 mm, UV kept): %d -> %d tris' % (tries[-1]['angle'], nt, nt2)
        R['A'][me.name] = {'users': users[:3], 'n_users': len(users), 'tris': [nt, nt2], 'tries': tries}
    R['A_total'] = {'tris_before': tot[0], 'tris_after': tot[1], 'saved': tot[0] - tot[1], 'objects_changed': sum(1 for v in R['A'].values() if v['tris'][1] < v['tris'][0])}
    # ---------------------------------------------------------------- B lossy small parts + seat cushions
    def apply_decimate(o, ratio, vgroup=None):
        m = o.modifiers.new('MHF_Dec', 'DECIMATE'); m.decimate_type = 'COLLAPSE'; m.ratio = ratio; m.use_collapse_triangulate = False
        if vgroup: m.vertex_group = vgroup; m.vertex_group_factor = 1.0
        dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg)
        nm = bpy.data.meshes.new_from_object(ev); o.modifiers.remove(m); return nm
    for n, ratio in LOSSY.items():
        o = D.objects.get(n)
        if o is None: R['problems'].append('missing ' + n); continue
        if o.modifiers or o.data.users > 1: R['problems'].append('%s has modifiers / shared mesh' % n); continue
        old = o.data; nt = tris_of(old); nm = apply_decimate(o, ratio); nm.name = old.name + '_mh'
        o.data = nm; nt2 = tris_of(nm); o['mhfix_p3'] = 'collapse decimation x%.2f: %d -> %d tris' % (ratio, nt, nt2)
        R['B'][n] = {'tris': [nt, nt2], 'ratio': ratio}
    def two_way_dev(me_a, me_b, mw):
        """max distance old verts -> new surface and new verts -> old surface (m, world)"""
        def bvh(me):
            return BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
        ba, bb = bvh(me_a), bvh(me_b); d1 = d2 = 0.0
        for v in me_a.vertices:
            r_ = bb.find_nearest(mw @ v.co); d1 = max(d1, r_[3] if r_[0] is not None else 1.0)
        for v in me_b.vertices:
            r_ = ba.find_nearest(mw @ v.co); d2 = max(d2, r_[3] if r_[0] is not None else 1.0)
        return d1, d2
    for mname in SEATS:
        me = D.meshes.get(mname)
        if me is None: R['B'][mname] = 'missing'; continue
        users = [x for x in D.objects if x.data == me]
        if not users: R['B'][mname] = 'no users'; continue
        o = users[0]
        if o.modifiers: R['problems'].append('%s has modifiers' % o.name); continue
        idx = [i for i, s_ in enumerate(me.materials) if s_ and s_.name in SEAT_MATS]
        vs = sorted({v for p in me.polygons if p.material_index in idx for v in p.vertices})
        other = {v for p in me.polygons if p.material_index not in idx for v in p.vertices}
        vs = [v for v in vs if v not in other]          # leather border verts locked (seams / piping stay put)
        nt = tris_of(me); tries = []; nm = None
        for ratio in SEAT_RATIOS:
            vg = o.vertex_groups.new(name='MHF_SeatDec'); vg.add(vs, 1.0, 'REPLACE')
            cand = apply_decimate(o, ratio, vg.name); o.vertex_groups.remove(vg)
            d1, d2 = two_way_dev(me, cand, o.matrix_world); tries.append({'ratio': ratio, 'tris': tris_of(cand), 'dev_mm': [round(d1 * 1000, 2), round(d2 * 1000, 2)]})
            if max(d1, d2) <= SEAT_TOL: nm = cand; break
            bpy.data.meshes.remove(cand)
        if nm is None: R['B'][mname] = {'tris': [nt, nt], 'users': len(users), 'skipped': 'deviation', 'tries': tries}; continue
        nm.name = mname + '_mh'
        for u in users: u.data = nm
        for u in users:                                  # Blender keeps group names on the mesh: drop the helper group wherever it shows
            if 'MHF_SeatDec' in u.vertex_groups: u.vertex_groups.remove(u.vertex_groups['MHF_SeatDec'])
            u['mhfix_p3'] = 'seat leather collapse decimation (border verts locked) x%.2f: %d -> %d tris per seat (max dev %.1f mm)' % (tries[-1]['ratio'], nt, tris_of(nm), max(tries[-1]['dev_mm']))
        R['B'][mname] = {'tris': [nt, tris_of(nm)], 'users': len(users), 'leather_verts': len(vs), 'tries': tries}
    R['B_saved'] = sum((v['tris'][0] - v['tris'][1]) * v.get('users', 1) for v in R['B'].values() if isinstance(v, dict))
    if R['problems']: raise RuntimeError(str(R['problems']))
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, copy=True)
    R['out'] = OUT; R['new_md5'] = md5f(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1, default=str); print('MHFIX_P3_DONE', R.get('ok'))
