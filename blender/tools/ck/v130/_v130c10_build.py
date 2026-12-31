# DO328JET v1.30 step C10 (2026-10-26, the author: "Alright that's much better you can deploy it") - v10g glareshield: one flat underside plane
# (CKPT_GSUnder10 replaces CKPT_GS_Soffit, recessed flood lights), raked end faces, panel patch; plus the earlier step-C linings.
# Based on _v130c3_build.py:
# DO328JET v1.30 step C - window linings + glareshield ends rebuilt to the D-CIRJ pano (cloud generators /home/claude/do328/pano2:
# apbuild2.py (A-posts, silhouettes solved to the photo edges), strip.py (windshield header), gsend.py (glareshield v13: straight lip to the
# post, coaming to the glass, end slab / navy face + ear / cove / bead / return)).  Payload v130c_payload.json (world-space meshes + params).
#   blender -b <v130b.blend> --factory-startup --python _v130c_build.py -- <payload.json> <out.blend> <report.json>
import bpy, bmesh, sys, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; PAY, OUT, REP = a
P = json.load(open(PAY)); D = bpy.data; R = {'deleted': [], 'added': {}, 'errors': []}
coll = D.collections['INT_Cockpit']
# 1 delete
for n in P['delete']:
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n); continue
    for ch in list(o.children):
        mw = ch.matrix_world.copy(); ch.parent = None; ch.matrix_world = mw; R.setdefault('unparented', []).append(ch.name)
    me = o.data if o.type == 'MESH' else None; D.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0: D.meshes.remove(me)
    R['deleted'].append(n)
# 2 add
for j in P['add']:
    if D.objects.get(j['name']): R['errors'].append('exists ' + j['name']); continue
    me = D.meshes.new(j['name']); bm = bmesh.new()
    vs = [bm.verts.new(v) for v in j['verts']]; bm.verts.ensure_lookup_table()
    nf = 0
    for f, k in zip(j['faces'], j['fmat']):
        try:
            fc = bm.faces.new([vs[i] for i in f]); fc.material_index = k; fc.smooth = True; nf += 1
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.normal_update()
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > math.radians(48): e.smooth = False
    bm.to_mesh(me); bm.free()
    for mn in j['mats']:
        m = D.materials.get(mn)
        if m is None: R['errors'].append('material ' + mn)
        me.materials.append(m)
    o = D.objects.new(j['name'], me); coll.objects.link(o); o['detail_v130'] = 'v1.30 pano rebuild (2026-10-26): ' + j['name']
    R['added'][j['name']] = [len(me.vertices), nf]
bpy.context.view_layer.update()
# 3 centre post narrowing (world BL scale below the flare)
cp = P['centrepost']; o = D.objects['CKPT_CentrePost']; M = o.matrix_world; Mi = M.inverted(); k = 0
for v in o.data.vertices:
    w = M @ v.co
    if w.z < cp['zhi']:
        s = cp['k'] + (1 - cp['k']) * min(1.0, max(0.0, (w.z - cp['zlo']) / (cp['zhi'] - cp['zlo']))); w.x *= s; v.co = Mi @ w; k += 1
o['detail_v130'] = 'v1.30: BL x%.3f below WL %.2f (pano centre-post edge)' % (cp['k'], cp['zlo']); R['centrepost_verts'] = k
# 4 glareshield lip warp (world)
gw = P['gs_warp']; tab = np.array(gw['tab']); o = D.objects['CKPT_Glareshield']; M = o.matrix_world; Mi = M.inverted(); k = 0
for v in o.data.vertices:
    w = M @ v.co; b = abs(w.x)
    if b <= 0.24: continue
    ds = float(np.interp(b, tab[:, 0], tab[:, 1])); dw = float(np.interp(b, tab[:, 0], tab[:, 2])); f = min(1.0, max(0.0, (w.y - gw['sta0']) / gw['sta_w']))
    if f > 0: w.y += ds * f; w.z += dw * f; v.co = Mi @ w; k += 1
o['detail_v130'] = 'v1.30: lip outboard of |BL| 0.24 warped onto the pano lip line'; R['gs_warp_verts'] = k
# 5 liner trim (header zone, both sides)
t = P['liner_trim']; o = D.objects['CKPT_Liner']; M = o.matrix_world
A0 = np.array(t['a']); E = np.array(t['e']); NN = np.array(t['nn']); NI = np.array(t['nin'])
bm = bmesh.new(); bm.from_mesh(o.data); kill = []
for f in bm.faces:
    c = np.array(M @ f.calc_center_median())
    for sg in (1, -1):
        cc = c * [sg, 1, 1] - A0; s = cc @ E; x = -(cc @ NN); y = cc @ NI
        if t['s0'] <= s <= t['s1'] and t['xmin'] < x < t['xmax'] and -0.03 < y < t['ymax']: kill.append(f); break
bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update()
o['detail_v130'] = 'v1.30: %d faces cut under the new windshield header' % len(kill); R['liner_trim_faces'] = len(kill)
bpy.context.view_layer.update()
# 6 re-seat the A-post cards / button / fitting on the new posts (rigid per side)
def world_verts(o): M = o.matrix_world; return np.array([M @ v.co for v in o.data.vertices])
groups = {}
for n, post in P['cards'].items(): groups.setdefault(post, []).append(n)
for post, names in groups.items():
    po = D.objects[post]; bm = bmesh.new(); bm.from_mesh(po.data); bm.transform(po.matrix_world); bvh = BVHTree.FromBMesh(bm)
    ref = D.objects[names[0]]; V = world_verts(ref); c = V.mean(0); u, s, vt = np.linalg.svd(V - c); n_old = vt[2]
    cen = np.array([0.0, 4.0, 3.0])
    if n_old @ (cen - c) < 0: n_old = -n_old
    loc, nrm, idx, dist = bvh.find_nearest(Vector(c)); n_new = np.array(nrm)
    if n_new @ (cen - np.array(loc)) < 0: n_new = -n_new
    # surface offset of the old cards above the old post = keep 1.5 mm
    rot = Vector(n_old).rotation_difference(Vector(n_new)).to_matrix(); Rm = np.array(rot)
    T = np.array(loc) + n_new * 0.0015
    for n in names:
        o = D.objects[n]; M = o.matrix_world; Mi = M.inverted()
        for v in o.data.vertices:
            w = np.array(M @ v.co); w2 = T + Rm @ (w - c); v.co = Mi @ Vector(w2)
        o.data.update(); o['detail_v130'] = 'v1.30: re-seated on ' + post
    R.setdefault('cards', {})[post] = {'moved_by': float(np.linalg.norm(T - c)), 'angle_deg': math.degrees(Vector(n_old).angle(Vector(n_new)))}
    bm.free()
# 7 rigid moves (yokes / columns / boots back to the photo position)
mv = P.get('move')
if mv:
    import re as _re
    S = {o.name for o in D.objects if _re.match(mv['regex'], o.name)}; t = Vector(mv['delta']); n = 0
    for o in D.objects:
        if o.name not in S: continue
        p = o.parent; anc = False
        while p is not None:
            if p.name in S: anc = True; break
            p = p.parent
        if not anc: o.matrix_world = Matrix.Translation(t) @ o.matrix_world; n += 1
        o['v130_regC'] = list(mv['delta'])
    R['moved_yokes'] = [n, sorted(S)]
bpy.context.view_layer.update()
# 8 v10g: centre glareshield face bottom row onto the flat underside plane (after the lip warp)
gp = P['gs_plane']; o = D.objects['CKPT_Glareshield']; M = o.matrix_world; Mi = M.inverted(); k = 0
def sfc(b): return float(np.interp(b, gp['sf_b'], gp['sf_s'])) if b <= gp['sf_b'][-1] else gp['sf_s'][-1] + (b - gp['sf_b'][-1]) * (gp['sf_s'][-1] - gp['sf_s'][-2]) / (gp['sf_b'][-1] - gp['sf_b'][-2])
for v in o.data.vertices:
    w = M @ v.co; b = abs(w.x)
    if w.z < gp['zmax'] and b <= gp['bmax'] and w.y > sfc(b) - gp['tol']:
        w.z = gp['z0'] + gp['k'] * (w.y - gp['s0']); v.co = Mi @ w; k += 1
o.data.update(); o['detail_v130g'] = 'v1.30 v10g: face bottom row on the flat underside plane'; R['gs_plane_verts'] = k
# 9 v10g: flood lights recessed into the underside pockets (all verts onto the pocket floor)
lp = P['lamps']; R['lamps'] = {}
for n, off in lp['objects'].items():
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n); continue
    M = o.matrix_world; Mi = M.inverted(); zz = []
    for v in o.data.vertices:
        w = M @ v.co; b = abs(w.x); s = min(w.y, sfc(b))
        w.z = gp['z0'] + gp['k'] * (s - gp['s0']) + lp['depth'] - off; v.co = Mi @ w; zz.append(w.z)
    o.data.update(); o['detail_v130g'] = 'v1.30 v10g: recessed 4 mm into the flat underside'; R['lamps'][n] = [len(zz), min(zz), max(zz)]
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
json.dump(R, open(REP, 'w'), indent=1); print('V130C10', len(R['added']), R['errors'])
