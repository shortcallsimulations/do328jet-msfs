# Fan-blade unwrap r1, step 4: apply the new UV_TEX to ENG_Fan_L / _R and save a REVIEW COPY (main never saved), then test-grid renders
# (after = new UVs, before = the shipped UVs restored in memory after the save).  Plan from the cloud (fan_unwrap.py q4 + fan_pack.py
# f_hub 0.65 / f_hidden 0.15 / margin 4 px; mk_plan.py): blade front / back side one island each, all 22 blades and both fans stacked;
# spinner 4 quarters, hub band 4 quarters, hub back disc, tip parts (r1b: front / back faces of the tip parts as separate islands;
# r1 had them mirrored); every other ENGINE island untouched.
#   blender -b <main.blend> --factory-startup --python _fan_uv_apply.py -- <fan_plan_r1.npz> <out.blend> <render dir>
import bpy, sys, os, json, math, time, hashlib, traceback, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; PLAN, OUT, REND = a[0], a[1], a[2]; os.makedirs(REND, exist_ok=True); os.makedirs(os.path.dirname(OUT), exist_ok=True)
D = bpy.data; R = {'src': D.filepath, 't0': time.strftime('%H:%M:%S')}
def _md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
h = lambda arr: hashlib.md5(np.ascontiguousarray(arr).tobytes()).hexdigest()
FANS = ('ENG_Fan_L', 'ENG_Fan_R')
OLD = {}
try:
    R['base_md5'] = _md5(D.filepath)
    P = np.load(PLAN); UV = P['uv'].astype(np.float32)
    bpy.context.scene.frame_set(0)
    for n in FANS:
        me = D.objects[n].data; nl = len(me.loops)
        lv = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', lv)
        ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls)
        lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
        if (h(lv), h(ls), h(lt)) != (str(P['lv_md5']), str(P['ls_md5']), str(P['lt_md5'])): raise RuntimeError(n + ': topology differs from the plan')
        if [u.name for u in me.uv_layers] != ['UV_TEX']: raise RuntimeError(n + ': UV layers ' + str([u.name for u in me.uv_layers]))
        old = np.empty(nl * 2, np.float32); me.uv_layers['UV_TEX'].data.foreach_get('uv', old); OLD[n] = old
        if not np.array_equal(old.reshape(-1, 2), P['old_uv_' + n[-1]]): raise RuntimeError(n + ': UV_TEX changed since the dump')
        me.uv_layers['UV_TEX'].data.foreach_set('uv', UV.ravel()); me.update()
        D.objects[n]['tex_set_uv'] = 'gbe r6 2026-11-13 + fan r1 2026-11-14: UV_TEX for texture set ENGINE (gbe_uv_build.py, fan_uv_apply.py)'
    # stats on the applied UVs
    st = {}
    for n in FANS:
        me = D.objects[n].data; uvl = me.uv_layers['UV_TEX'].data; a3 = 0.0; au = 0.0; nflip = 0; mn = [9, 9]; mx = [-9, -9]
        for p in me.polygons:
            u = [uvl[i].uv for i in p.loop_indices]; a3 += p.area
            sa = sum((u[k].x * u[(k + 1) % len(u)].y - u[(k + 1) % len(u)].x * u[k].y) for k in range(len(u))) * 0.5
            au += abs(sa); nflip += sa < 0
            for q in u: mn = [min(mn[0], q.x), min(mn[1], q.y)]; mx = [max(mx[0], q.x), max(mx[1], q.y)]
        st[n] = dict(faces=len(me.polygons), flipped=int(nflip), uv_min=[round(x, 4) for x in mn], uv_max=[round(x, 4) for x in mx], uv_area_counted=round(au, 4))
    R['stats'] = st
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['new_md5'] = _md5(OUT); R['main_md5_after'] = _md5(D.filepath); R['ok'] = R['main_md5_after'] == R['base_md5']
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(OUT + '.json', 'w'), indent=1)
# ---- test-grid renders (scene changes after the save; nothing is saved) ----
if R.get('ok'):
    try:
        G = 1024; cells = 64; y, x = np.mgrid[0:G, 0:G]; cx = x * cells // G; cy = y * cells // G
        hue = ((cx * 7 + cy * 13) % 24) / 24.0; chk = ((cx + cy) % 2).astype(np.float32)
        import colorsys
        lut = np.array([colorsys.hsv_to_rgb(hh / 24.0, 0.55, 1.0) for hh in range(24)], np.float32)
        rgb = lut[((cx * 7 + cy * 13) % 24)] * (0.55 + 0.45 * chk)[..., None]
        line = ((x % (G // cells)) == 0) | ((y % (G // cells)) == 0); rgb[line] = 0.1
        img = D.images.new('FANGRID', G, G); px = np.concatenate([rgb, np.ones((G, G, 1), np.float32)], -1)
        img.pixels.foreach_set(px.ravel())
        mat = D.materials.new('FANGRID'); mat.use_nodes = True; nt = mat.node_tree
        bs = nt.nodes.get('Principled BSDF'); tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; tx.interpolation = 'Closest'
        nt.links.new(tx.outputs['Color'], bs.inputs['Base Color']); nt.nodes.active = tx
        for n in FANS:
            for ms in D.objects[n].material_slots: ms.material = mat
        sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
        sc.display.shading.show_cavity = False; sc.render.resolution_x, sc.render.resolution_y = 1200, 900; sc.render.resolution_percentage = 100
        sc.display.render_aa = '8'; sc.render.film_transparent = False
        for o in D.objects:
            if o.name.startswith(('NAC_CowlDoor', 'NAC_DoorL', 'NAC_DoorR', 'NAC_CowlRod', 'NAC_OilDoor')): o.hide_render = True
        cd = D.cameras.new('RC'); cam = D.objects.new('RC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.01
        F = D.objects['ENG_Fan_L'].matrix_world.translation.copy()
        V = {'inlet': (F + Vector((0.0, -2.6, 0.05)), F, 20, False), 'iso_front': (F + Vector((0.55, -0.75, 0.35)), F + Vector((0, -0.05, 0)), 40, True),
             'iso_close': (F + Vector((0.30, -0.50, 0.12)), F + Vector((0.0, -0.05, 0.12)), 38, True), 'iso_rear': (F + Vector((-0.5, 0.78, 0.3)), F, 40, True)}
        keep_vis = {o.name: o.hide_render for o in D.objects}
        def shoot(tag):
            for vn, (C, Tg, fov, iso) in V.items():
                for o in D.objects:
                    if o.type in ('MESH', 'CURVE'): o.hide_render = keep_vis[o.name] if not iso else (o.name != 'ENG_Fan_L')
                cam.location = C; cam.rotation_euler = (Tg - C).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
                sc.render.filepath = os.path.join(REND, 'fan_%s_%s.png' % (tag, vn)); bpy.ops.render.render(write_still=True)
        shoot('after')
        for n in FANS:
            me = D.objects[n].data; me.uv_layers['UV_TEX'].data.foreach_set('uv', OLD[n]); me.update()
        shoot('before')
        R['renders'] = list(V)
    except Exception:
        R['render_err'] = traceback.format_exc()[-2000:]
    json.dump(R, open(OUT + '.json', 'w'), indent=1)
print('FAN_UV_APPLY_DONE', R.get('ok'))
