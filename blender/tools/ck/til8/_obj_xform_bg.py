# Generic background edit of object rest transforms (2026-10-22, first use: tiller rest heading 90 deg inboard - the author "Ok to apply the 90°").
#   blender -b <main.blend> --python _obj_xform_bg.py -- <spec.json> <new.blend>      -> new (next to the main file) + <new>.json
#   spec: {object: {"rot_z_deg": new value, "expect_rot_z_deg": current value (checked to 0.01 deg)}, ...}
# Children follow their parents (parent-relative transforms untouched).  Nothing else is changed.
import bpy, sys, os, json, math, hashlib, traceback
a = sys.argv[sys.argv.index('--') + 1:]; SPEC = json.load(open(a[0])); NEW = a[1]
D = bpy.data; R = {'spec': SPEC, 'done': {}}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
try:
    R['base_md5'] = md5(D.filepath)
    for n, s in SPEC.items():
        o = D.objects[n]; cur = math.degrees(o.rotation_euler.z)
        if 'expect_rot_z_deg' in s and abs(cur - s['expect_rot_z_deg']) > 0.01: raise RuntimeError('%s rot z %.3f, expected %.3f' % (n, cur, s['expect_rot_z_deg']))
        if o.animation_data and o.animation_data.action: raise RuntimeError('%s has an action - rest rotation would be overridden' % n)
        o.rotation_euler.z = math.radians(s['rot_z_deg'])
        bpy.context.view_layer.update()
        R['done'][n] = {'from_deg': round(cur, 4), 'to_deg': s['rot_z_deg'], 'world': [round(x, 4) for x in o.matrix_world.translation],
                        'children': {c.name: [round(x, 4) for x in c.matrix_world.translation] for c in o.children}}
    if os.path.normcase(os.path.dirname(NEW)) != os.path.normcase(os.path.dirname(D.filepath)): raise RuntimeError('new file must sit next to the main file')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=NEW); R['new_md5'] = md5(NEW); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('XFORM_DONE', R.get('ok'), R.get('err', '')[-300:])
