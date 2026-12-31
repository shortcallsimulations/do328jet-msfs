# DO328JET v1.43 (2026-10-28) group 2 - the author's squawks 3-17 after v1.41/v1.42: the window lining, both A-posts, the windshield header,
# the centre post and the windshield sill rebuilt as ONE smooth moulding (CKPT_WinMould, both sides), ceiling liner cleaned where the new
# solid covers it, forward sill vents dropped, doc alcove duplicate wall, stow door r2 (uniform seam) + clip realigned, panel-wing gap strip,
# footwell side plate closing the hole behind the AIRFLOW knob / hand mic.
# the author: "the window lining and A frame are one smooth continuous plastic piece like in the pictures" ... sheets r4: "Build and deploy".
#   blender -b <main copy> --factory-startup --python _v143_build.py -- <payload.json> <out.blend> <report.json>
import bpy, bmesh, sys, json, math
from mathutils import Vector, kdtree
a = sys.argv[sys.argv.index('--') + 1:]; PAY, OUT, REP = a
P = json.load(open(PAY)); D = bpy.data; R = {'errors': [], 'warn': []}; TAG = P['tag']
bpy.context.scene.frame_set(0)
def obj(n):
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n)
    return o
def animated(o): return bool(o.animation_data and o.animation_data.action)
def build_mesh(name, verts, faces, fmat, mats, sharp_deg, weld):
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
            fc = bm.faces.new(vv); fc.material_index = k; fc.smooth = True; nf += 1
        except ValueError: bad += 1
    loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.normal_update(); lim = math.radians(sharp_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > lim: e.smooth = False
    bm.to_mesh(me); bm.free()
    for mn in mats: me.materials.append(D.materials.get(mn))
    return me, nf, bad
import traceback
def guard(fn, *a):
    try: fn(*a)
    except Exception: R['errors'].append('%s%s: %s' % (fn.__name__, a[:1], traceback.format_exc()[-900:]))
def tris_to_vf(tris):
    V, F = [], []
    for t in tris: F.append([len(V), len(V) + 1, len(V) + 2]); V += t
    return V, F
# ---------------------------------------------------------------- 0 checks
for mn in set(['M_CkLiner'] + [m for j in P['replace'].values() for m in j['mats']] + [j['mat'] for j in P['append'].values()]):
    if D.materials.get(mn) is None: R['errors'].append('material ' + mn)
like = obj(P['new']['like']); colls = [c.name for c in like.users_collection] if like else []
# ---------------------------------------------------------------- 1 delete the old frame / GS-end lining / bead / header / centre post
R['deleted'] = []
for n in P['delete']:
    o = obj(n)
    if o is None: continue
    if animated(o) or o.children: R['errors'].append('cannot delete (animated / has children) ' + n); continue
    me = o.data; D.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0: D.meshes.remove(me)
    R['deleted'].append(n)
# ---------------------------------------------------------------- 2 new moulding
def new_mould():
    j = P['new']; nm = j['name']
    if D.objects.get(nm) is not None: R['errors'].append('exists ' + nm); return
    me, nf, bad = build_mesh(nm, j['verts'], j['faces'], j['fmat'], j['mats'], j['sharp_deg'], j['weld'])
    ob = D.objects.new(nm, me)
    for cn in colls: D.collections[cn].objects.link(ob)
    if not colls: bpy.context.scene.collection.objects.link(ob)
    ob['detail_v143'] = TAG + j['note']
    xs = [v.co.x for v in me.vertices]
    R['new'] = {'name': nm, 'verts': len(me.vertices), 'faces': nf, 'bad': bad, 'colls': [c.name for c in ob.users_collection],
                'bl_range': [round(min(xs), 4), round(max(xs), 4)]}
    if bad: R['warn'].append('%s: %d faces not created' % (nm, bad))
guard(new_mould)
# ---------------------------------------------------------------- 3 face deletions (liner, forward sill vents, doc alcove wall)
def face_del(n, cents):
    o = obj(n)
    if o is None: return
    if animated(o): R['errors'].append('animated ' + n); return
    kd = kdtree.KDTree(len(cents))
    for k, c in enumerate(cents): kd.insert(Vector(c), k)
    kd.balance(); Mw = o.matrix_world; me = o.data; me.calc_loop_triangles()
    # exact triangle deletion: a polygon whose loop triangles are all listed goes; a partly listed polygon is replaced by its
    # unlisted loop triangles (same vertices, material, smooth flag and UVs), so the result matches the cloud preview triangle for triangle
    hit, ntri, used = {}, {}, set(); keep_tris = {}
    for t in me.loop_triangles:
        ntri[t.polygon_index] = ntri.get(t.polygon_index, 0) + 1
        co, k, dist = kd.find(Mw @ t.center)
        if dist is not None and dist < 2e-4: hit.setdefault(t.polygon_index, []).append(t.index); used.add(k)
    for t in me.loop_triangles:
        p = t.polygon_index
        if p in hit and len(hit[p]) < ntri[p] and t.index not in hit[p]: keep_tris.setdefault(p, []).append(tuple(t.vertices))
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    dead = [bm.faces[i] for i in sorted(hit)]                         # references taken before any face is added
    srcs = {p: bm.faces[p] for p in keep_tris}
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
    loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(me); bm.free(); me.update(); me.calc_loop_triangles()
    R.setdefault('face_del', {})[n] = {'listed': len(cents), 'matched': len(used), 'polys_hit': len(hit), 'partial_polys': len(keep_tris),
                                       'tris_recreated': nre, 'polys_left': len(me.polygons), 'tris_left': len(me.loop_triangles)}
    if len(used) < len(cents): R['warn'].append('%s: %d listed triangles not found' % (n, len(cents) - len(used)))
    o['detail_v143'] = TAG + 'faces removed under / around the window moulding r4'
for n, c in P['face_del'].items(): guard(face_del, n, c)
# ---------------------------------------------------------------- 4 replaced meshes (stow doors r2, clips)
def replace_mesh(n, j):
    o = obj(n)
    if o is None: return
    if animated(o): R['errors'].append('animated, not replaced ' + n); return
    Mi = o.matrix_world.inverted(); V, F = tris_to_vf(j['tris']); V = [list(Mi @ Vector(v)) for v in V]
    old = o.data; nm = old.name
    me, nf, bad = build_mesh(nm + '_v143', V, F, j['fmat'], j['mats'], j['sharp_deg'], j['weld'])
    o.data = me
    if old.users == 0: D.meshes.remove(old)
    me.name = nm; o['detail_v143'] = TAG + j['note']
    R.setdefault('replace', {})[n] = [len(me.vertices), nf, bad]
    if bad: R['warn'].append('%s: %d faces not created' % (n, bad))
for n, j in P['replace'].items(): guard(replace_mesh, n, j)
# ---------------------------------------------------------------- 5 appended faces (gap strip, footwell side plate)
def append(n, j):
    o = obj(n)
    if o is None: return
    if animated(o): R['errors'].append('animated ' + n); return
    me = o.data; names = [m.name if m else None for m in me.materials]
    if j['mat'] not in names: me.materials.append(D.materials.get(j['mat'])); names.append(j['mat'])
    k = names.index(j['mat']); Mi = o.matrix_world.inverted()
    bm = bmesh.new(); bm.from_mesh(me); n0 = len(bm.faces); nf = 0
    box = 'Footwell' in n
    for t in j['tris']:
        vs = [bm.verts.new(Mi @ Vector(p)) for p in t]
        try: f = bm.faces.new(vs); f.material_index = k; f.smooth = not box; nf += 1
        except ValueError: pass
    bm.to_mesh(me); bm.free(); me.update()
    R.setdefault('append', {})[n] = {'added': nf, 'of': len(j['tris']), 'faces_before': n0, 'faces_after': len(me.polygons), 'mat_index': k}
    o['detail_v143'] = TAG + j['note']
for n, j in P['append'].items(): guard(append, n, j)
# ---------------------------------------------------------------- save
R['objects'] = len(D.objects)
bpy.context.scene.frame_set(0); bpy.context.view_layer.update()
if not R['errors']:
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
R['ok'] = not R['errors']
json.dump(R, open(REP, 'w'), indent=1); print('V143_DONE', R['ok'], R['errors'][:5])
