# DO328JET v1.46.2 (2026-10-28) pedestal flood light 2LA006672-00 - payload builder (from the v1.46.1 builder):
#   setloc (object origin / rotation, before replace) -> replace (world triangles -> local, object kept) -> new objects ->
#   face_del (+ append, keeps UVs on the rest) -> custom props -> save
#   blender -b <main copy> --factory-startup --python _v1462_build.py -- <payload.json> <payload.npz> <out.blend> <report.json>
import bpy, bmesh, sys, json, math, traceback, hashlib
import numpy as np
from mathutils import Vector, Euler, kdtree
a = sys.argv[sys.argv.index('--') + 1:]; PAYJ, PAYN, OUT, REP = a
P = json.load(open(PAYJ)); D = bpy.data; R = {'errors': [], 'warn': []}; TAG = P['tag']
R['npz_md5_ok'] = hashlib.md5(open(PAYN, 'rb').read()).hexdigest() == P['npz_md5']
if not R['npz_md5_ok']: R['errors'].append('payload npz md5 mismatch')
Z = np.load(PAYN)
bpy.context.scene.frame_set(0)
def obj(n):
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n)
    return o
def animated(o): return bool(o.animation_data and o.animation_data.action)
def guard(fn, *args):
    try: fn(*args)
    except Exception: R['errors'].append('%s%s: %s' % (fn.__name__, args[:1], traceback.format_exc()[-900:]))
def build_mesh(name, verts, faces, fmat, mats, sharp_deg, weld, smooth=True):
    me = D.meshes.new(name); bm = bmesh.new()
    for v in verts: bm.verts.new(Vector(v))
    bm.verts.ensure_lookup_table()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld); bm.verts.ensure_lookup_table()
    kd = kdtree.KDTree(len(bm.verts))
    for k, v in enumerate(bm.verts): kd.insert(v.co, k)
    kd.balance(); surv = list(bm.verts); idx = [kd.find(Vector(v))[1] for v in verts]
    nf = 0; bad = 0
    for f, k in zip(faces, fmat):
        vv = [surv[idx[i]] for i in f]
        if len(set(vv)) < len(vv): bad += 1; continue
        try:
            fc = bm.faces.new(vv); fc.material_index = int(k); fc.smooth = smooth; nf += 1
        except ValueError: bad += 1
    loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.normal_update(); lim = math.radians(sharp_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > lim: e.smooth = False
    bm.to_mesh(me); bm.free()
    for mn in mats: me.materials.append(D.materials.get(mn))
    return me, nf, bad
def tris_to_vf(T):
    T = np.asarray(T, float); V = T.reshape(-1, 3).tolist(); F = np.arange(len(V)).reshape(-1, 3).tolist(); return V, F
# ---------------------------------------------------------------- 0 checks
allm = set([m for j in P['replace'].values() for m in j['mats']] + [m for j in P['new'].values() for m in j['mats']] + [j['append_mat'] for j in P['face_del'].values()])
for mn in allm:
    if D.materials.get(mn) is None: R['errors'].append('material ' + mn)
for n in list(P['replace']) + list(P['face_del']) + list(P['setloc']):
    o = obj(n)
    if o is None: continue
    if o.type == 'MESH' and o.data.users != 1: R['errors'].append('shared mesh ' + n)
    if animated(o): R['errors'].append('animated ' + n)
for n in P['new']:
    if D.objects.get(n) is not None: R['errors'].append('exists ' + n)
# ---------------------------------------------------------------- 1 setloc (parent-relative loc / rot; children follow)
R['setloc'] = {}
def setloc(n, j):
    o = obj(n)
    if o is None: return
    before = [list(o.location), list(o.rotation_euler)]
    o.location = Vector(j['loc']); o.rotation_euler = Euler(j['rot'], o.rotation_euler.order)
    o['detail_v1462_origin'] = TAG + 'origin moved %s -> %s' % ([round(v, 5) for v in before[0]], [round(v, 5) for v in j['loc']])
    R['setloc'][n] = {'before': before, 'after': [list(o.location), list(o.rotation_euler)]}
if not R['errors']:
    for n, j in P['setloc'].items(): guard(setloc, n, j)
    bpy.context.view_layer.update()
# ---------------------------------------------------------------- 2 replace (world triangles -> local, object kept)
def replace_mesh(n, j, T, mi):
    o = obj(n)
    if o is None: return
    Mi = o.matrix_world.inverted(); V, F = tris_to_vf(T); V = [list(Mi @ Vector(v)) for v in V]
    old = o.data; nm = old.name
    me, nf, bad = build_mesh(nm + '_v1462', V, F, mi.tolist(), j['mats'], j['sharp_deg'], j['weld'], j.get('smooth', True))
    o.data = me
    if old.users == 0: D.meshes.remove(old)
    me.name = nm; o['detail_v1462'] = TAG + j['note']
    R.setdefault('replace', {})[n] = {'verts': len(me.vertices), 'faces': nf, 'bad': bad, 'in_tris': len(T)}
    if bad: R['warn'].append('%s: %d faces not created' % (n, bad))
if not R['errors']:
    for n, j in P['replace'].items(): guard(replace_mesh, n, j, Z['rep__%s__T' % n], Z['rep__%s__mi' % n])
# ---------------------------------------------------------------- 3 new objects (world space, identity transform)
def new_obj(n, j, T, mi):
    me, nf, bad = build_mesh(n, *tris_to_vf(T), mi.tolist(), j['mats'], 35.0, j['weld'], j['smooth'])
    ob = D.objects.new(n, me); D.collections[j['coll']].objects.link(ob); ob['detail_v1462'] = TAG + j['note']
    R.setdefault('new', {})[n] = {'faces': nf, 'bad': bad, 'verts': len(me.vertices), 'coll': j['coll']}
    if bad: R['warn'].append('%s: %d faces not created' % (n, bad))
if not R['errors']:
    for n, j in P['new'].items(): guard(new_obj, n, j, Z['new__%s__T' % n], Z['new__%s__mi' % n])
# ---------------------------------------------------------------- 4 face deletion + append (keeps UVs on the rest)
def face_del(n, cents, app, mat):
    o = obj(n)
    if o is None: return
    kd = kdtree.KDTree(len(cents))
    for k, c in enumerate(cents): kd.insert(Vector(c), k)
    kd.balance(); Mw = o.matrix_world; me = o.data; me.calc_loop_triangles()
    hit, ntri, used = {}, {}, set(); keep_tris = {}
    for t in me.loop_triangles:
        ntri[t.polygon_index] = ntri.get(t.polygon_index, 0) + 1
        co, k, dist = kd.find(Mw @ t.center)
        if dist is not None and dist < 2e-4: hit.setdefault(t.polygon_index, []).append(t.index); used.add(k)
    for t in me.loop_triangles:
        p = t.polygon_index
        if p in hit and len(hit[p]) < ntri[p] and t.index not in hit[p]: keep_tris.setdefault(p, []).append(tuple(t.vertices))
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    dead = [bm.faces[i] for i in sorted(hit)]; srcs = {p: bm.faces[p] for p in keep_tris}
    uvl = list(bm.loops.layers.uv.values()); nre = 0
    for p, tl in keep_tris.items():
        src = srcs[p]; luv = {l.vert.index: [l[u].uv.copy() for u in uvl] for l in src.loops}
        for tv in tl:
            try: f = bm.faces.new([bm.verts[i] for i in tv])
            except ValueError: continue
            f.material_index = src.material_index; f.smooth = src.smooth; nre += 1
            for l in f.loops:
                for u, val in zip(uvl, luv.get(l.vert.index, [])): l[u].uv = val
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    names = [m.name if m else None for m in me.materials]; k = names.index(mat); Mi = o.matrix_world.inverted(); na = 0
    for t in app:
        vs = [bm.verts.new(Mi @ Vector(p)) for p in t]
        try: f = bm.faces.new(vs); f.material_index = k; f.smooth = False; na += 1
        except ValueError: pass
    loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(me); bm.free(); me.update(); me.calc_loop_triangles()
    R.setdefault('face_del', {})[n] = {'listed': len(cents), 'matched': len(used), 'polys_hit': len(hit), 'partial_polys': len(keep_tris), 'tris_recreated': nre,
                                       'appended': na, 'of': len(app), 'polys_left': len(me.polygons), 'tris_left': len(me.loop_triangles)}
    if len(used) < len(cents): R['errors'].append('%s: %d listed triangles not found' % (n, len(cents) - len(used)))
    o['detail_v1462'] = TAG + P['face_del'][n]['note']
if not R['errors']:
    for n, j in P['face_del'].items(): guard(face_del, n, Z['fdel__%s__C' % n].tolist(), Z['app__%s__T' % n].tolist(), j['append_mat'])
# ---------------------------------------------------------------- 5 custom props
if not R['errors']:
    for n, pr in P.get('props', {}).items():
        o = obj(n)
        if o is None: continue
        for k, v in pr.items(): o[k] = v
# ---------------------------------------------------------------- save
R['objects'] = len(D.objects)
bpy.context.scene.frame_set(0); bpy.context.view_layer.update()
R['world'] = {n: [list(r) for r in D.objects[n].matrix_world] for n in list(P['setloc']) + ['OH_PEDFLOOD_PED_FLOOD_LAMP_Lens'] if D.objects.get(n)}
if not R['errors']: bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
R['ok'] = not R['errors']
json.dump(R, open(REP, 'w'), indent=1); print('V1462_DONE', R['ok'], R['errors'][:5])
