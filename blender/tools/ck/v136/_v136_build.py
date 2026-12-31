# DO328JET v1.36 (2026-10-27, the author: "Should we deploy what we've done so far" ... "the sim isn't running go ahead and deploy")
#   - window surround stage 1 (CKPT_WinFrame_L/R ring + A-post, CKPT_WinSeal_L/R thin seal; liner window edge warped under the flange,
#     sill vents re-seated, A-post cards re-seated) + r2 two-facet sill + stage 2 lining nose
#   - glareshield-end junction j14b: one flat lining box (CKPT_GSEnd7_Lining_L/R), navy end face = centre face continued
#     (CKPT_GSEnd5_Face_L/R), straight slab underside (CKPT_GSEnd5_Slab_L/R), smooth cord (CKPT_GSEnd5_Bead_L/R), web deleted,
#     CKPT_GSUnder10 trimmed to the new face bottom line, A-post foot flush with the recess (in CKPT_WinFrame_L/R)
# Cloud generators: /home/claude/do328/wf (gen_ring.py, variant.py, payload_s2.py), /home/claude/do328/jn (box13.py, box14.py), v136/payload_v136.py
#   blender -b <main copy> --factory-startup --python _v136_build.py -- <payload.json> <out.blend> <report.json>
import bpy, bmesh, sys, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
a = sys.argv[sys.argv.index('--') + 1:]; PAY, OUT, REP = a
P = json.load(open(PAY)); D = bpy.data; R = {'deleted': [], 'added': {}, 'errors': []}
TAG = 'v1.36 (2026-10-27): '
coll = D.collections['INT_Cockpit']
bpy.context.scene.frame_set(0)
# 1 delete
for n in P['delete']:
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n); continue
    for ch in list(o.children):
        mw = ch.matrix_world.copy(); ch.parent = None; ch.matrix_world = mw; R.setdefault('unparented', []).append(ch.name)
    me = o.data if o.type == 'MESH' else None; D.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0: D.meshes.remove(me)
    R['deleted'].append(n)
# 2 add (world coordinates, identity object transform)
for j in P['add']:
    if D.objects.get(j['name']): R['errors'].append('exists ' + j['name']); continue
    me = D.meshes.new(j['name']); bm = bmesh.new()
    vs = [bm.verts.new(v) for v in j['verts']]; bm.verts.ensure_lookup_table(); nf = 0; bad = 0
    for f, k in zip(j['faces'], j['fmat']):
        try:
            fc = bm.faces.new([vs[i] for i in f]); fc.material_index = k; fc.smooth = True; nf += 1
        except ValueError: bad += 1
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.normal_update(); lim = math.radians(j.get('sharp_deg', 48.0))
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > lim: e.smooth = False
    bm.to_mesh(me); bm.free()
    for mn in j['mats']:
        m = D.materials.get(mn)
        if m is None: R['errors'].append('material ' + mn)
        me.materials.append(m)
    o = D.objects.new(j['name'], me); coll.objects.link(o); o['detail_v136'] = TAG + j['name']
    R['added'][j['name']] = [len(me.vertices), nf, bad, sum(len(p.vertices) - 2 for p in me.polygons)]
bpy.context.view_layer.update()
# 3 liner warp: CKPT_Liner vertices just inside the side-window ring pushed out under the new flange (LH, then RH mirrored)
lw = P['liner_warp']; S = np.array(lw['S']); U = np.array(lw['U']); N = np.array(lw['N'])
kd = KDTree(len(S))
for i, s in enumerate(S): kd.insert(Vector(s), i)
kd.balance()
o = D.objects[lw['object']]; M = o.matrix_world; Mi = M.inverted(); cnt = [0, 0]
def warp(w):
    co, i, d = kd.find(Vector(w))
    if not (lw['rows'][0] <= i <= lw['rows'][1]) or d >= lw['dmax']: return None
    dv = w - S[i]; x = dv @ U[i]; y = dv @ N[i]
    if -0.02 < x < lw['xedge'] and lw['ymin'] < y < lw['ymax']: return w + (lw['xedge'] - x) * U[i]
    return None
for v in o.data.vertices:
    w = np.array(M @ v.co); w2 = warp(w); side = 0
    if w2 is None:
        wm = w * [-1, 1, 1]; w3 = warp(wm)
        if w3 is not None: w2 = w3 * [-1, 1, 1]; side = 1
    if w2 is not None: v.co = Mi @ Vector(w2); cnt[side] += 1
o.data.update(); o['detail_v136'] = TAG + 'liner window edge warped under the new frame flange (%d L / %d R verts)' % tuple(cnt); R['liner_warp'] = cnt
# 4 sill vents: split CKPT_WinSillDeco_L/R by connected components, drop the base strip (no M_OH_Grille), rigid 4x4 per grille
vt = P['vents']; R['vents'] = {}
for n, sg in vt['objects'].items():
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n); continue
    M = o.matrix_world; Mi = M.inverted(); bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    # components as the cloud generator (wf/vents.py): faces connected through vertices at the same position (0.05 mm keys),
    # so each grille keeps its liner-coloured surround; the largest component is the base strip
    par = {}
    def fnd(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    key = {}
    for v in bm.verts:
        w = M @ v.co; k = (round(w.x * 20000), round(w.y * 20000), round(w.z * 20000)); key[v.index] = k; par.setdefault(k, k)
    for f in bm.faces:
        ks = [key[v.index] for v in f.verts]; r0 = fnd(ks[0])
        for k in ks[1:]:
            r1 = fnd(k)
            if r1 != r0: par[r1] = r0
    cmap = {}
    for f in bm.faces: cmap.setdefault(fnd(key[f.verts[0].index]), []).append(f)
    comps = sorted(cmap.values(), key=len, reverse=True)
    kill = []; done = []
    for ci, comp in enumerate(comps):
        if ci == 0:
            if vt.get('drop_base_strip'): kill += comp
            continue
        tri = []
        for f in comp:
            vv = [np.array(M @ l.vert.co) for l in f.loops]
            for t in range(1, len(vv) - 1): tri += [vv[0], vv[t], vv[t + 1]]
        c = np.mean(tri, 0); cm = c * [sg, 1, 1]
        best = min(vt['grilles'], key=lambda g: np.linalg.norm(np.array(g['centroid']) - cm)); dist = float(np.linalg.norm(np.array(best['centroid']) - cm))
        if dist > 0.01: R['errors'].append('vent match %s %.4f' % (n, dist)); continue
        Mx = np.array(best['matrix']); Fm = np.diag([sg, 1, 1, 1.0]); Mx = Fm @ Mx @ Fm
        vset = {v for f in comp for v in f.verts}
        for v in vset:
            w = np.append(np.array(M @ v.co), 1.0); w2 = Mx @ w; v.co = Mi @ Vector(w2[:3])
        done.append(round(dist, 5))
    bmesh.ops.delete(bm, geom=list(set(kill)), context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update()
    o['detail_v136'] = TAG + '%d sill vents re-seated on the new sill shelf, base strip dropped' % len(done); R['vents'][n] = [done, len(set(kill)), [len(c) for c in comps]]
bpy.context.view_layer.update()
# 5 re-seat the A-post cards / button / fitting on the new posts (rigid per side, as v1.30 c10)
def world_verts(o): M = o.matrix_world; return np.array([M @ v.co for v in o.data.vertices])
groups = {}
for n, post in P['cards'].items(): groups.setdefault(post, []).append(n)
for post, names in groups.items():
    po = D.objects[post]; bm = bmesh.new(); bm.from_mesh(po.data); bm.transform(po.matrix_world); bvh = BVHTree.FromBMesh(bm)
    ref = D.objects[names[0]]; V = world_verts(ref); c = V.mean(0); u, s, vt_ = np.linalg.svd(V - c); n_old = vt_[2]
    cen = np.array([0.0, 4.0, 3.0])
    if n_old @ (cen - c) < 0: n_old = -n_old
    loc, nrm, idx, dist = bvh.find_nearest(Vector(c)); n_new = np.array(nrm)
    if n_new @ (cen - np.array(loc)) < 0: n_new = -n_new
    rot = Vector(n_old).rotation_difference(Vector(n_new)).to_matrix(); Rm = np.array(rot)
    T = np.array(loc) + n_new * 0.0015
    for n in names:
        o = D.objects[n]; M = o.matrix_world; Mi = M.inverted()
        for v in o.data.vertices:
            w = np.array(M @ v.co); w2 = T + Rm @ (w - c); v.co = Mi @ Vector(w2)
        o.data.update(); o['detail_v136'] = TAG + 're-seated on ' + post
    R.setdefault('cards', {})[post] = {'moved_by': float(np.linalg.norm(T - c)), 'angle_deg': math.degrees(Vector(n_old).angle(Vector(n_new)))}
    bm.free()
# 6 CKPT_GSUnder10: vertices outboard of |BL| b0 aft of the new navy face bottom line slid forward onto it (in the underside plane)
g = P['gsunder']; o = D.objects[g['object']]; M = o.matrix_world; Mi = M.inverted(); k = 0
for v in o.data.vertices:
    w = M @ v.co; b = abs(w.x)
    if b <= g['b0'] + 1e-6: continue
    s = g['s0'] + g['ds'] * (b - g['b0']) + g['eps']
    if w.y > s: w.y = s; w.z = g['z0'] + g['kz'] * s; v.co = Mi @ w; k += 1
bm = bmesh.new(); bm.from_mesh(o.data); n0 = len(bm.faces)
bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])
bm.to_mesh(o.data); n1 = len(o.data.polygons); bm.free(); o.data.update()
o['detail_v136'] = TAG + '%d verts slid onto the j14b navy face bottom line' % k; R['gsunder'] = [k, n0, n1]
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
json.dump(R, open(REP, 'w'), indent=1); print('V136', len(R['added']), R['errors'])
