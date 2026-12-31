# DO328JET photo-match audit renders (2026-10-22): the main file in BACKGROUND (never saved) rendered through solved photo cameras.
#   blender -b <main.blend> --factory-startup --python _pm_rend_bg.py -- <args.json>
#   args: {"out": dir, "views": [{"name", "M" (4x4 cam matrix), "lens", "shift" [x, y], "fit", "W", "H", "regions": [[tag, x0, y0, x1, y1]]
#          (pinhole pixels of the full W x H frame; [] = whole frame), "scale" (default 1), "hide": [name prefixes], "modes": ["ev", "id"]}]}
#   ev = EEVEE, material colours (viewport colour where the base colour is not textured - what msfs_export writes), LTX lettering with
#        its atlas, world ambient + an area light at the camera; id = Workbench flat random object colours (object boundaries).
#   Hidden: EXT collections, glazing, cutters / refs, lit twins, click spots, env occluder, lights.
import bpy, sys, os, json, math, time, traceback
from mathutils import Matrix, Vector
A = json.load(open(sys.argv[sys.argv.index('--') + 1])); OUT = A['out']; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'t0': time.strftime('%H:%M:%S'), 'file': D.filepath, 'done': []}
try:
    sc.frame_set(0)
    for c in D.collections:
        if c.name.startswith('EXT'): c.hide_render = True
    base_hidden = set()
    for o in D.objects:
        if (o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'GLASS_', 'LIVE_')) or o.name.endswith('_Lit') or '_Lit_' in o.name or 'Click' in o.name
                or o.name.startswith('INT_EnvOccluder') or o.type == 'LIGHT' or o.get('msfs_env_occluder')):
            o.hide_render = True
        if o.hide_render: base_hidden.add(o.name)
    for m in D.materials:
        if not m.use_nodes or not m.node_tree: continue
        for p in m.node_tree.nodes:
            if p.type == 'BSDF_PRINCIPLED' and not p.inputs['Base Color'].is_linked: p.inputs['Base Color'].default_value = tuple(m.diffuse_color)
    eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    EEVEE = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
    sc.world = sc.world or D.worlds.new('W'); sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get('Background')
    if bg: bg.inputs['Color'].default_value = (0.62, 0.64, 0.67, 1.0); bg.inputs['Strength'].default_value = float(A.get('world', 0.9))
    sc.view_settings.view_transform = 'Standard'
    ld = D.lights.new('PML', 'AREA'); ld.size = 0.5; L = D.objects.new('PML', ld); sc.collection.objects.link(L)
    cd = D.cameras.new('PMC'); cam = D.objects.new('PMC', cd); sc.collection.objects.link(cam); sc.camera = cam
    rd = sc.render; rd.resolution_percentage = 100; rd.film_transparent = False
    rd.image_settings.file_format = 'PNG'
    for v in A['views']:
        M = Matrix(v['M']); cam.matrix_world = M; cd.type = 'PERSP'; cd.sensor_fit = v.get('fit', 'HORIZONTAL'); cd.sensor_width = 36.0
        cd.sensor_height = 36.0; cd.lens = v['lens']; cd.shift_x, cd.shift_y = v['shift']; cd.clip_start = 0.02; cd.clip_end = 60
        L.matrix_world = M; ld.energy = float(v.get('light_w', A.get('light_w', 30.0)))
        s = float(v.get('scale', 1.0)); W, H = int(v['W']), int(v['H']); rd.resolution_x, rd.resolution_y = int(round(W * s)), int(round(H * s))
        hide = tuple(v.get('hide', []))
        for o in D.objects:
            if o.type in ('MESH', 'CURVE'): o.hide_render = (o.name in base_hidden) or (bool(hide) and o.name.startswith(hide))
        regs = v.get('regions') or [['full', 0, 0, W, H]]
        for mode in v.get('modes', ['ev']):
            if mode == 'ev':
                rd.engine = EEVEE
                try: sc.eevee.taa_render_samples = int(v.get('samples', 32))
                except Exception: pass
            elif mode == 'oid':                                  # exact object index in R*256+G (B = 77), written to <out>/_oid_names.json
                rd.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'OBJECT'
                sh.show_cavity = False; sh.show_shadows = False; sh.show_object_outline = False; sh.show_backface_culling = False
                sh.show_specular_highlight = False; rd.dither_intensity = 0.0; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
                try: sc.display.render_aa = 'OFF'
                except Exception: pass
                if not R.get('oid_names'):
                    def s2l(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                    names = {}
                    for i, o in enumerate(D.objects):
                        k = i + 1; r_, g_ = k // 256, k % 256; o.color = (s2l(r_ / 255), s2l(g_ / 255), s2l(77 / 255), 1.0); names[k] = o.name
                    R['oid_names'] = True; json.dump(names, open(os.path.join(OUT, '_oid_names.json'), 'w'))
                sc.world.color = (0, 0, 0)
            else:
                rd.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'RANDOM'
                sh.show_cavity = False; sh.show_shadows = False; sh.show_object_outline = False; sh.show_backface_culling = False
                try: sc.display.render_aa = 'OFF'
                except Exception: pass
            for tag, x0, y0, x1, y1 in regs:
                full = (x0, y0, x1, y1) == (0, 0, W, H)
                rd.use_border = not full; rd.use_crop_to_border = not full
                if not full: rd.border_min_x, rd.border_max_x, rd.border_min_y, rd.border_max_y = x0 / W, x1 / W, 1 - y1 / H, 1 - y0 / H
                rd.filepath = os.path.join(OUT, '%s_%s_%s.png' % (v['name'], tag, mode)); bpy.ops.render.render(write_still=True)
                R['done'].append(os.path.basename(rd.filepath))
    R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(os.path.join(OUT, '_pm_result.json'), 'w'), indent=1); print('PM_REND_DONE', R.get('ok'), R.get('err', '')[-300:])
