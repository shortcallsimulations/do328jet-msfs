# DO328JET cabin review renders (c2, 2026-10-24) - a blend in BACKGROUND (never saved), EEVEE, AgX, cabin ceiling lights.
#   blender -b <file.blend> --factory-startup --python _cab_rend_bg.py -- <args.json> <out_dir> <tag>
#   args: {"world": s, "world_ext": s, "cabin_lights": W (0 = none), "fill_w": W, "exposure": ev, "samples": n,
#          "views": [{"name", "M": 4x4 | "cam": [x,y,z] + "tgt": [x,y,z], "lens" (mm, 36 mm sensor), "ortho": scale, "clip_start",
#                     "W", "H", "scale", "frame", "anim_only": [name prefixes whose actions play; others frozen at frame 0],
#                     "ext": bool (show the EXT collections), "hide": [name prefixes], "only_tag": "before|after" (skip otherwise)}]}
#   Hidden always: cutters / refs, lit twins, click spots, env occluder, lights; EXT collections unless "ext".
import bpy, sys, os, json, math, time, traceback
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; A = json.load(open(a[0])); OUT = a[1]; TAG = a[2]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'t0': time.strftime('%H:%M:%S'), 'file': D.filepath, 'done': []}
try:
    sc.frame_set(0)
    EXTC = [c for c in D.collections if c.name.startswith('EXT')]
    base_hidden = set()
    for o in D.objects:
        if (o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_')) or o.name.endswith('_Lit') or '_Lit_' in o.name or 'Click' in o.name
                or o.name.startswith('INT_EnvOccluder') or o.type == 'LIGHT' or o.get('msfs_env_occluder')):
            o.hide_render = True
        if o.hide_render: base_hidden.add(o.name)
    NOTEX = bool(A.get('notex', False))                      # clay-ish: textures unlinked (base colour = viewport colour, no normal maps)
    for m in D.materials:
        if not m.use_nodes or not m.node_tree: continue
        for p in m.node_tree.nodes:
            if p.type != 'BSDF_PRINCIPLED': continue
            if NOTEX:
                for k in ('Base Color', 'Normal', 'Roughness', 'Metallic'):
                    for l in list(p.inputs[k].links): m.node_tree.links.remove(l)
            if not p.inputs['Base Color'].is_linked: p.inputs['Base Color'].default_value = tuple(m.diffuse_color)
    eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
    try: sc.eevee.taa_render_samples = int(A.get('samples', 32))
    except Exception: pass
    sc.world = sc.world or D.worlds.new('W'); sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get('Background')
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = float(A.get('exposure', 0.0))
    try: sc.view_settings.look = 'None'
    except Exception: pass
    # cabin ceiling lights: area lights along the aisle under the ceiling, facing down
    LW = float(A.get('cabin_lights', 0.0)); CL = []
    if LW > 0:
        for i, y in enumerate([5.6 + 1.25 * k for k in range(8)]):
            ld = D.lights.new('CABL%d' % i, 'AREA'); ld.shape = 'RECTANGLE'; ld.size = 0.30; ld.size_y = 1.0; ld.energy = LW
            L = D.objects.new('CABL%d' % i, ld); sc.collection.objects.link(L); L.location = (0.15, y, 3.50); CL.append(L)
    fd = D.lights.new('FILL', 'AREA'); fd.size = 0.4; FL = D.objects.new('FILL', fd); sc.collection.objects.link(FL)
    cd = D.cameras.new('CRC'); cam = D.objects.new('CRC', cd); sc.collection.objects.link(cam); sc.camera = cam
    rd = sc.render; rd.resolution_percentage = 100; rd.film_transparent = False; rd.image_settings.file_format = 'PNG'
    ANIM = {o.name: o.animation_data.action for o in D.objects if o.animation_data and o.animation_data.action}
    for v in A['views']:
        if v.get('only_tag') and v['only_tag'] != TAG: continue
        if TAG in v.get('skip_tags', []): continue
        # --- animation: only the listed prefixes play
        sc.frame_set(0)
        pre = tuple(v.get('anim_only', []))
        for n, act in ANIM.items():
            o = D.objects[n]; o.animation_data.action = act if (pre and n.startswith(pre)) else None
        sc.frame_set(int(v.get('frame', 0)))
        if not pre:
            for n, act in ANIM.items(): D.objects[n].animation_data.action = None
        # --- visibility
        ext = bool(v.get('ext', False))
        for c in EXTC: c.hide_render = not ext
        hide = tuple(v.get('hide', []))
        for o in D.objects:
            if o.type in ('MESH', 'CURVE'): o.hide_render = (o.name in base_hidden) or (bool(hide) and o.name.startswith(hide))
        if bg:
            bg.inputs['Color'].default_value = (0.62, 0.66, 0.72, 1.0) if ext else (0.60, 0.61, 0.63, 1.0)
            bg.inputs['Strength'].default_value = float(v.get('world', A.get('world_ext', 1.0) if ext else A.get('world', 0.4)))
        for L in CL: L.hide_render = bool(v.get('no_cabin_lights', False))
        # --- camera
        if 'M' in v: M = Matrix(v['M'])
        else:
            C, T = Vector(v['cam']), Vector(v['tgt']); up = Vector(v.get('up', (0, 0, 1)))
            q = (T - C).to_track_quat('-Z', 'Y'); M = q.to_matrix().to_4x4(); M.translation = C
            if 'up' in v:                                         # explicit up (plan views)
                f = (T - C).normalized(); r = f.cross(up).normalized(); u = r.cross(f)
                M = Matrix(((r.x, u.x, -f.x, C.x), (r.y, u.y, -f.y, C.y), (r.z, u.z, -f.z, C.z), (0, 0, 0, 1)))
        cam.matrix_world = M; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.clip_end = 80
        cd.clip_start = float(v.get('clip_start', 0.02))
        if v.get('ortho'): cd.type = 'ORTHO'; cd.ortho_scale = float(v['ortho'])
        else: cd.type = 'PERSP'; cd.lens = float(v.get('lens', 24.0))
        cd.shift_x, cd.shift_y = v.get('shift', [0.0, 0.0])
        FL.matrix_world = M; fd.energy = float(v.get('fill_w', A.get('fill_w', 3.0)))
        s = float(v.get('scale', 1.0)); W, H = int(v.get('W', 1440)), int(v.get('H', 1080))
        rd.resolution_x, rd.resolution_y = int(round(W * s)), int(round(H * s))
        rd.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, v['name'])); bpy.ops.render.render(write_still=True)
        R['done'].append(os.path.basename(rd.filepath))
    R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(os.path.join(OUT, '_rend_%s.json' % TAG), 'w'), indent=1); print('CAB_REND_DONE', R.get('ok'), R.get('err', '')[-300:])
