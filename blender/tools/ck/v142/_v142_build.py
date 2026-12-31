# DO328JET v1.42 (2026-10-28) group 1 - the author's squawks after v1.41: side CB panels r10 (TMJ Fig. 5 outline: ~9 cm taller, 6 x 9 breakers at
# 48.7 mm, low soft bezel, r9 down angles), eye reference indicator r2 (dark shelf, blue / white / blue balls, white in front) replacing the
# EPI parts of CKPT_PostPlacards, LDG EMG pocket liner lowered 5.6 cm (missed the v1.30 registration dz).
# the author: "Pocket fix looks good"; CB / EPI sheet r2: "Very nice".
#   blender -b <main copy> --factory-startup --python _v142_build.py -- <payload.json> <out.blend> <report.json>
import bpy, bmesh, sys, json, math
from mathutils import Vector, Matrix, Quaternion
a = sys.argv[sys.argv.index('--') + 1:]; PAY, OUT, REP = a
P = json.load(open(PAY)); D = bpy.data; R = {'errors': [], 'warn': []}; TAG = P['tag']
bpy.context.scene.frame_set(0)
def obj(n):
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n)
    return o
def fcurves(o):
    ad = o.animation_data
    if not (ad and ad.action): return []
    try: return list(ad.action.fcurves)
    except Exception:
        out = []
        for l in ad.action.layers:
            for s in l.strips:
                for cb in s.channelbags: out += list(cb.fcurves)
        return out
def build_mesh(name, verts, faces, fmat, mats, sharp_deg, weld):
    me = D.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new(Vector(v)) for v in verts]; bm.verts.ensure_lookup_table()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld); bm.verts.ensure_lookup_table()
    # remove_doubles keeps one vert per cluster: map every input vert to its survivor by position
    from mathutils import kdtree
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
def replace_mesh(n, j):
    o = obj(n)
    if o is None: return
    if o.type != 'MESH': R['errors'].append('not a mesh ' + n); return
    for mn in j['mats']:
        if D.materials.get(mn) is None: R['errors'].append('material %s (%s)' % (mn, n)); return
    if o.animation_data and o.animation_data.action: R['errors'].append('animated, not replaced ' + n); return
    Mi = o.matrix_world.inverted(); V = [list(Mi @ Vector(v)) for v in j['verts']]
    old = o.data; nm = old.name
    me, nf, bad = build_mesh(nm + '_v142', V, j['faces'], j['fmat'], j['mats'], j['sharp_deg'], j['weld'])
    o.data = me
    if old.users == 0: D.meshes.remove(old)
    me.name = nm; o['detail_v142'] = TAG + j['note']
    R.setdefault('meshes', {})[n] = [len(me.vertices), nf, bad]
    if bad: R['warn'].append('%s: %d faces not created' % (n, bad))
# ---------------------------------------------------------------- 1 CB panels r10
for n, j in P['meshes'].items(): replace_mesh(n, j)
# ---------------------------------------------------------------- 2 eye reference: drop the old EPI faces, add CKPT_EPI
def epi():
    E = P['epi']; o = obj(E['del_obj'])
    if o is None: return
    if o.animation_data and o.animation_data.action: R['errors'].append('post placards animated'); return
    names = [m.name if m else None for m in o.data.materials]; kill = set(i for i, nm in enumerate(names) if nm in E['del_mats'])
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    dead = [f for f in bm.faces if f.material_index in kill]; nd = len(dead)
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(o.data); bm.free(); o.data.update()
    j = E['new']; nm = j['name']
    if D.objects.get(nm) is not None: R['errors'].append('exists ' + nm); return
    for mn in j['mats']:
        if D.materials.get(mn) is None: R['errors'].append('material %s (%s)' % (mn, nm)); return
    me, nf, bad = build_mesh(nm, j['verts'], j['faces'], j['fmat'], j['mats'], j['sharp_deg'], j['weld'])
    ob = D.objects.new(nm, me)
    for c in o.users_collection: c.objects.link(ob)
    ob.parent = o.parent
    if o.parent is not None: ob.matrix_parent_inverse = o.parent.matrix_world.inverted()
    ob['detail_v142'] = TAG + j['note']
    R['epi'] = {'deleted_faces': nd, 'post_faces_left': len(o.data.polygons), 'new_faces': nf, 'bad': bad, 'colls': [c.name for c in ob.users_collection],
                'parent': o.parent.name if o.parent else None, 'world_bbox_z': [round(min((ob.matrix_world @ v.co).z for v in me.vertices), 4), round(max((ob.matrix_world @ v.co).z for v in me.vertices), 4)]}
    if bad: R['warn'].append('EPI: %d faces not created' % bad)
epi()
# ---------------------------------------------------------------- 3 LDG EMG pocket liner: the missing v1.30 dz
def pocket():
    J = P['pocket']; o = obj(J['obj'])
    if o is None: return
    if o.animation_data and o.animation_data.action: R['errors'].append('pocket animated'); return
    z0 = min((o.matrix_world @ v.co).z for v in o.data.vertices)
    Mw = o.matrix_world.copy(); Mw.translation.z += J['dz']
    o.matrix_world = Mw; bpy.context.view_layer.update()
    z1 = min((o.matrix_world @ v.co).z for v in o.data.vertices)
    o['v130_reg'] = J['v130_reg']; o['detail_v142'] = TAG + 'LDG EMG pocket liner lowered %.3f (v1.30 registration dz had been missed)' % J['dz']
    R['pocket'] = {'zmin_before': round(z0, 4), 'zmin_after': round(z1, 4), 'location': [round(c, 4) for c in o.location], 'parent': o.parent.name if o.parent else None}
pocket()
# ---------------------------------------------------------------- save
R['objects'] = len(D.objects)
bpy.context.scene.frame_set(0); bpy.context.view_layer.update()
if not R['errors']:
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
R['ok'] = not R['errors']
json.dump(R, open(REP, 'w'), indent=1); print('V142_DONE', R['ok'], R['errors'][:5])
