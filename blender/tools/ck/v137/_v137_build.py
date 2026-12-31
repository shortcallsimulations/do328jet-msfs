# DO328JET v1.37 (2026-10-27, the author: "Looks great go ahead and build") - forward side wall pass (cloud fw20 r20f, jn/fw20.py mk20.py)
#   - side console lowered 1 cm (cons19 world z-warp) and extended 7 cm aft (cons20 world STA shift), console edges > 30 deg sharp
#   - tiller / tiller placard / lid finger hole moved to the photo positions
#   - hand mics stowed in the WingLower bore (30 deg up), mic clips / cords / cheek / old stow doors deleted
#   - new stow wall (harmonic surface) with stow door (traced from the pano), wall-coloured paper clip, 16 cm access cover + screws
#   - LH doc compartment: square forward rim (DocAlcove / DocBackWall flattened, CKPT_DocRimReturn_L), side panels trimmed to the new rim
#   blender -b <main copy> --factory-startup --python _v137_build.py -- <payload.json> <out.blend> <report.json>
import bpy, bmesh, sys, json, math
import numpy as np
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; PAY, OUT, REP = a
P = json.load(open(PAY)); D = bpy.data; R = {'errors': []}; TAG = P['tag']
bpy.context.scene.frame_set(0)
def ss(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def obj(n):
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n)
    return o
def world_warp(o, fn, label):
    """fn(W (n,3) world) -> new world coords; applied to the base mesh vertices"""
    me = o.data; M = o.matrix_world; Mi = M.inverted()
    W = np.array([tuple(M @ v.co) for v in me.vertices]); W2 = fn(W); k = np.abs(W2 - W).max(1) > 1e-7
    for i in np.where(k)[0]: me.vertices[i].co = Mi @ Vector(W2[i])
    me.update(); o['detail_v137'] = TAG + label; return int(k.sum())
def tag(o, s): o['detail_v137'] = (o.get('detail_v137', TAG) + ' | ' + s) if o.get('detail_v137') else TAG + s
# 1 console lowering (cons19): same weights as the cloud
c19 = P['cons19']; DZ = c19['dz']; R['cons19'] = {}
def zf(w): return lambda W: W + np.c_[np.zeros(len(W)), np.zeros(len(W)), DZ * w(W)]
for n in c19['box']:
    o = obj(n)
    if o: R['cons19'][n] = world_warp(o, zf(lambda W: ss((W[:, 2] - 2.10) / 0.20)), 'console -1 cm')
for n in c19['footwell']:
    o = obj(n)
    if o: R['cons19'][n] = world_warp(o, zf(lambda W: ss((W[:, 2] - 2.10) / 0.20) * ss((W[:, 1] - 3.16) / 0.10)), 'console -1 cm (fades forward of STA 3.26)')
for n in c19['winglower']:
    o = obj(n)
    if o: R['cons19'][n] = world_warp(o, zf(lambda W: ss((W[:, 2] - 2.10) / 0.20) * ss((2.515 - W[:, 2]) / 0.025)), 'lower step follows the console -1 cm')
for n in c19['sidepanel']:
    o = obj(n)
    if o: R['cons19'][n] = world_warp(o, zf(lambda W: ss((2.43 - W[:, 2]) / 0.03) * (W[:, 1] < 3.905)), 'bottom edge follows the console -1 cm')
for n in c19['rigid_loc']:
    o = obj(n)
    if o: o.location.z += DZ; R['cons19'][n] = 'loc'
bpy.context.view_layer.update()
# 2 console aft extension (cons20)
c20 = P['cons20']; DX = c20['dx']; R['cons20'] = {}
def yf(w): return lambda W: W + np.c_[np.zeros(len(W)), DX * w(W), np.zeros(len(W))]
for n in c20['step']:
    o = obj(n)
    if o: R['cons20'][n] = world_warp(o, yf(lambda W: (W[:, 1] >= 3.88).astype(float)), 'console aft end +7 cm')
for n in c20['rigid']:
    o = obj(n)
    if o: R['cons20'][n] = world_warp(o, yf(lambda W: np.ones(len(W))), 'moved 7 cm aft with the console end')
for n in c20['stowunit']:
    o = obj(n)
    if o: R['cons20'][n] = world_warp(o, yf(lambda W: (W[:, 1] < 3.95).astype(float)), 'forward end panel 7 cm aft (console extended)')
# 3 LH doc compartment: forward inner wall flattened to the new rim
RIM = np.array(P['doc_flat']['rim']); R['doc_flat'] = {}
def docf(W):
    z = W[:, 2]; s = W[:, 1]; rs = np.interp(z, RIM[:, 2], RIM[:, 1])
    wz = ss((2.72 - z) / 0.03) * (np.abs(W[:, 0]) > 0.92) * (s < rs + 0.015) * (z > 2.44)
    W2 = W.copy(); W2[:, 1] = s + wz * ((rs - 0.002) - s); return W2
for n in P['doc_flat']['objects']:
    o = obj(n)
    if o: R['doc_flat'][n] = world_warp(o, docf, 'square forward rim (side wall flattened at STA 3.538)')
bpy.context.view_layer.update()
# 4 side panels trimmed forward of the (new) doc rim
RT = np.array(P['trim']['rim']); R['trim'] = {}
def rim_sta(z):
    z = np.asarray(z); out = np.interp(z, RT[:, 2], RT[:, 1])
    out = np.where(z <= RT[0, 2], RT[0, 1] - 0.004, out); out = np.where(z >= RT[-1, 2], RT[-1, 1] + 0.012, out); return out
for n in P['trim']['objects']:
    o = obj(n)
    if o is None: continue
    M = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    cen = np.array([tuple(M @ f.calc_center_median()) for f in bm.faces]); b = np.abs(cen[:, 0])
    m = (cen[:, 2] > 2.35) & (cen[:, 2] < 2.79) & (cen[:, 1] > 3.25) & (cen[:, 1] < rim_sta(cen[:, 2]) - 0.002) & (b > 0.7)
    kill = [bm.faces[i] for i in np.where(m)[0]]; n0 = len(bm.faces)
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update()
    R['trim'][n] = [n0, int(m.sum())]; tag(o, 'trimmed forward of the doc rim (%d faces), stow wall in front' % int(m.sum()))
# 5 hand mics into the WingLower bore (rigid world matrices)
R['mic'] = {}
for n, mx in P['mic'].items():
    o = obj(n)
    if o is None: continue
    Mx = Matrix([list(r) for r in mx]); o.matrix_world = Mx @ o.matrix_world; R['mic'][n] = [round(x, 4) for x in o.location]
    o['detail_v137'] = TAG + 'stowed in the round hole left of AIRFLOW (no cord, no clip)'
bpy.context.view_layer.update()
# 6 tiller / placard (object location, the knob follows its parent) and the lid finger hole
R['loc'] = {}
for n, d in P['loc_moves'].items():
    o = obj(n)
    if o: o.location += Vector(d); R['loc'][n] = [round(x, 4) for x in o.location]; tag(o, 'moved to the photo position, console -1 cm')
H = P['hole']; R['hole'] = {}
for n, sg in H['objects'].items():
    o = obj(n)
    if o is None: continue
    me = o.data; k = [i for i, m in enumerate(me.materials) if m and m.name == H['mat']]
    if not k: R['errors'].append('no hole material ' + n); continue
    vs = {v for p in me.polygons if p.material_index == k[0] for v in p.vertices}
    M = o.matrix_world; Mi = M.inverted(); d = Vector((H['d'][0] * sg, H['d'][1], H['d'][2]))
    for i in vs: me.vertices[i].co = Mi @ ((M @ me.vertices[i].co) + d)
    me.update(); R['hole'][n] = len(vs); tag(o, 'finger hole moved to the photo position')
bpy.context.view_layer.update()
# 7 delete
R['deleted'] = []
for n in P['delete']:
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n); continue
    for ch in list(o.children):
        mw = ch.matrix_world.copy(); ch.parent = None; ch.matrix_world = mw; R.setdefault('unparented', []).append(ch.name)
    me = o.data if o.type == 'MESH' else None; D.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0: D.meshes.remove(me)
    R['deleted'].append(n)
# 8 add (world coordinates, identity transform)
R['added'] = {}
for j in P['add']:
    if D.objects.get(j['name']): R['errors'].append('exists ' + j['name']); continue
    me = D.meshes.new(j['name']); bm = bmesh.new()
    vs = [bm.verts.new(v) for v in j['verts']]; bm.verts.ensure_lookup_table(); nf = 0; bad = 0
    for f, k in zip(j['faces'], j['fmat']):
        try:
            fc = bm.faces.new([vs[i] for i in f]); fc.material_index = k; fc.smooth = True; nf += 1
        except ValueError: bad += 1
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.normal_update(); lim = math.radians(j.get('sharp_deg', 40.0))
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > lim: e.smooth = False
    bm.to_mesh(me); bm.free()
    for mn in j['mats']:
        m = D.materials.get(mn)
        if m is None: R['errors'].append('material ' + mn)
        me.materials.append(m)
    o = D.objects.new(j['name'], me); D.collections[j.get('coll', 'INT_SideWall')].objects.link(o); o['detail_v137'] = TAG + 'new (forward side wall pass)'
    R['added'][j['name']] = [len(me.vertices), nf, bad, sum(len(p.vertices) - 2 for p in me.polygons)]
# 9 console shading: hard edges (> deg) marked sharp (they were all smooth -> dark gradients in the sim)
S = P['sharp']; lim = math.radians(S['deg']); R['sharp'] = {}
for n in S['objects']:
    o = obj(n)
    if o is None: continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); k = 0
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.smooth and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > lim: e.smooth = False; k += 1
    bm.to_mesh(o.data); bm.free(); o.data.update(); R['sharp'][n] = k; tag(o, '%d hard edges marked sharp' % k)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
json.dump(R, open(REP, 'w'), indent=1); print('V137', len(R['added']), R['errors'])
