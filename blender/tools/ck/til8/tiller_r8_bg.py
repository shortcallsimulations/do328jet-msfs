# DO328JET tiller r8 (2026-10-22) - background apply of the detailed tiller shape (tiller_r8.json, tiller local frame) on a copy of the
# main file; the author: "Ok to apply the 90 deg then the shape of the tiller needs to be detailed as well".
#   CKPT_Tiller        mesh replaced (object, transform = 90 deg inboard rest, props, steering clip untouched)
#   CKPT_Tiller_Knob   push button re-seated on the new nose (its own mesh and push clip untouched)
#   CKPT_TillerPlacard (option 'placard') turned about the tiller pivot by the same -70 deg as the rest heading, so it stays under the
#                      knob with its LEFT / RIGHT arc round the pivot (photos: the knob sits over the placard)
# usage: blender -b <main.blend> --python tiller_r8_bg.py -- <tiller_r8.json> <out.blend> [placard]
import bpy, sys, os, json, math, hashlib, traceback
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; TJ = json.load(open(a[0])); OUT = a[1]; PLAC = 'placard' in a[2:]
D = bpy.data; R = {'placard': PLAC}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
try:
    R['base_md5'] = md5(D.filepath)
    o = D.objects['CKPT_Tiller']; kn = D.objects['CKPT_Tiller_Knob']; pl = D.objects['CKPT_TillerPlacard']
    if abs(math.degrees(o.rotation_euler.z) + 180.0) > 0.01: raise RuntimeError('tiller rest heading is not -180 deg')
    for ob in (o, kn, pl):
        if ob.animation_data and ob.animation_data.action: raise RuntimeError(ob.name + ' has an action')
    R['knob_before'] = [round(c, 4) for c in kn.matrix_world.translation]; R['tris_before'] = sum(len(p.vertices) - 2 for p in o.data.polygons)
    me = D.meshes.new('TIL_r8'); me.from_pydata([tuple(v) for v in TJ['V']], [], [tuple(f) for f in TJ['F']]); me.update()
    me.polygons.foreach_set('material_index', TJ['M'])
    for m in TJ['mats']:
        mt = D.materials.get(m)
        if mt is None: raise RuntimeError('material missing: ' + m)
        me.materials.append(mt)
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(70))
    uv = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        for li in p.loop_indices:
            co = TJ['V'][me.loops[li].vertex_index]; uv.data[li].uv = (co[0] * 4 + co[1] * 4, co[2] * 4)
    old = o.data; o.data = me; me.name = 'CKPT_Tiller_r8'
    if old.users == 0: D.meshes.remove(old)
    bpy.context.view_layer.update()
    Mw = o.matrix_world.copy(); tip = Mw @ Vector(TJ['nose']['tip']); ax = (Mw.to_3x3() @ Vector(TJ['nose']['axis'])).normalized()
    q = ax.to_track_quat('Z', 'Y'); kn.matrix_world = Matrix.Translation(tip - ax * 0.004) @ q.to_matrix().to_4x4()
    bpy.context.view_layer.update()
    R['knob_after'] = [round(c, 4) for c in kn.matrix_world.translation]; R['tris_after'] = sum(len(p.vertices) - 2 for p in me.polygons)
    R['dims'] = TJ['dims']
    piv = Vector((o.location.x, o.location.y))
    if PLAC:
        t = math.radians(-70.0); d = Vector((pl.location.x, pl.location.y)) - piv
        nd = Vector((d.x * math.cos(t) - d.y * math.sin(t), d.x * math.sin(t) + d.y * math.cos(t)))
        R['placard_before'] = [round(pl.location.x, 4), round(pl.location.y, 4), round(math.degrees(pl.rotation_euler.z), 2)]
        pl.location.x, pl.location.y = piv.x + nd.x, piv.y + nd.y; pl.rotation_euler.z += t
        bpy.context.view_layer.update()
        mnx = min((pl.matrix_world @ Vector(c)).x for c in pl.bound_box)
        if mnx < 0.778: pl.location.x += 0.778 - mnx; bpy.context.view_layer.update()     # keep 3 mm inside the console's inboard edge (x 0.775)
        R['placard_nudge_mm'] = round(max(0.0, 0.778 - mnx) * 1000, 1)
        R['placard_after'] = [round(pl.location.x, 4), round(pl.location.y, 4), round(math.degrees(pl.rotation_euler.z), 2)]
    cs = [pl.matrix_world @ Vector(c) for c in pl.bound_box]
    R['placard_min_r_from_pivot_mm'] = round(min((Vector((c.x, c.y)) - piv).length for c in cs) * 1000, 1)
    R['placard_x_range'] = [round(min(c.x for c in cs), 4), round(max(c.x for c in cs), 4)]
    R['knob_over_placard'] = (min(c.x for c in cs) <= R['knob_after'][0] <= max(c.x for c in cs)) and (min(c.y for c in cs) <= R['knob_after'][1] <= max(c.y for c in cs))
    # handle underside clearance over the placard plane (console top + placard 1 mm)
    lo = min((Mw @ Vector(v)).z for v in TJ['V'] if v[0] > 0.045)
    R['handle_lowest_above_console_mm'] = round((lo - 2.453) * 1000, 1)
    o['til_r8'] = True
    if os.path.normcase(os.path.dirname(OUT)) == os.path.normcase(os.path.dirname(D.filepath)) or 'review' in OUT.lower():
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=OUT); R['new_md5'] = md5(OUT); R['ok'] = True
    else: raise RuntimeError('out must sit next to the main file or under a review folder')
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(OUT + '.json', 'w'), indent=1); print('TIL8_DONE', R.get('ok'), R.get('err', '')[-300:])
