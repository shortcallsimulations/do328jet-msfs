# r13 photo-match fixes (2026-10-22, the author: "do 1-3"): background build next to the main file.
#   blender -b <main.blend> --factory-startup --python _r13_apply.py -- apply_bg <new.blend> <r13_data.json>
# item 1: CKPT_VisorRail_L/R rebuilt (raised + shortened to the photo end cap), item 2: windshield head lip / centre-post flare /
# windshield seal compressed toward the glass top near the centre, item 3: side-window forward edge (seal, frame, A-post aft face)
# moved forward along the glass.  Vertex edits are by index with a per-object md5 guard (local coords as dumped).
import bpy, bmesh, sys, os, json, time, traceback, hashlib, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; MODE, OUTP, DATA = a[0], a[1], a[2]
D = bpy.data; R = {'mode': MODE, 'data': DATA, 'objects': {}, 'warn': []}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def md5_mesh(me):
    h = hashlib.md5()
    for v in me.vertices: h.update(('%.6f,%.6f,%.6f;' % tuple(v.co)).encode())
    return h.hexdigest()
def is_ident(o): return all(abs(o.matrix_world[i][j]-(1.0 if i == j else 0.0)) < 1e-9 for i in range(4) for j in range(4))
try:
    bpy.context.scene.frame_set(0); R['base_md5'] = md5f(D.filepath); R['data_md5'] = md5f(DATA)
    J = json.load(open(DATA))
    for n, e in J['verts'].items():
        o = D.objects[n]; me = o.data
        if not is_ident(o): raise RuntimeError(n + ': transform is not identity')
        if me.users > 1: raise RuntimeError(n + ': shared mesh')
        if len(me.vertices) != e['nv']: raise RuntimeError('%s: %d verts, data %d' % (n, len(me.vertices), e['nv']))
        if md5_mesh(me) != e['md5']: raise RuntimeError(n + ': mesh changed since the dump')
        mx = 0.0
        for i, co in zip(e['idx'], e['co']):
            v = me.vertices[i]; d = (Vector(co)-v.co).length; mx = max(mx, d); v.co = co
        me.update(); o['pm_r13'] = e['tag']
        R['objects'][n] = {'moved': len(e['idx']), 'max_mm': round(mx*1000, 1), 'md5_after': md5_mesh(me)}
    for n, e in J['rails'].items():
        o = D.objects[n]; old = o.data
        if not is_ident(o): raise RuntimeError(n + ': transform is not identity')
        if md5_mesh(old) != J['rail_md5'][n]: raise RuntimeError(n + ': rail changed since the dump')
        mat = old.materials[0]
        me = D.meshes.new(n + '_r13'); bm = bmesh.new()
        vv = [bm.verts.new(Vector(c)) for c in e['verts']]; bm.verts.ensure_lookup_table()
        for f in e['faces']: bm.faces.new([vv[i] for i in f])
        bm.normal_update()
        for f in bm.faces: f.smooth = True
        bm.to_mesh(me); bm.free(); me.materials.append(mat)
        # sharp edges by angle (> 40 deg), as on the C2 rail
        me.update(); sharp = me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE')
        bm = bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table(); flags = [False]*len(bm.edges)
        for ed in bm.edges:
            if len(ed.link_faces) == 2 and ed.link_faces[0].normal.angle(ed.link_faces[1].normal, 0) > math.radians(40): flags[ed.index] = True
        bm.free(); sharp.data.foreach_set('value', flags)
        o.data = me; o['pm_r13'] = 'r13_item1_rail'
        if old.users == 0: D.meshes.remove(old)
        R['objects'][n] = {'verts': len(me.vertices), 'faces': len(me.polygons), 'sharp': sum(flags), 'md5_after': md5_mesh(me)}
    R['ok'] = True
    if MODE == 'apply_bg':
        if os.path.normcase(os.path.dirname(OUTP)) != os.path.normcase(os.path.dirname(D.filepath)): raise RuntimeError('new file must sit next to the main file')
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=OUTP); R['new_md5'] = md5f(OUTP)
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(OUTP + '.json', 'w'), indent=1); print('R13_DONE', R.get('ok'), R.get('err', '')[-300:])
