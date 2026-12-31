# Dorsal fin + pylon aft fairing shape review r1/r2 (r2: 'mode': 'wb' close-ups; r3: per-view 'hide' prefixes, 'under' light) (2026-11-13; the author: "confirm the shape of the dorsal and the fairing behind the engine ...
# and where the 'pinch' previously was" = PYL_FlapFairing tip, squawk #2 of 2026-10-29, smoothed in v1.49.1).
# Background on the MAIN .blend (read-only, nothing saved), frame 0. Views:
#   'cv2' cameras = existing photo solves (tools\tail\cam_*_tailpts.json: rvec, tvec, f; principal point at the centre, no distortion)
#                   -> beauty render + an ID pass (main shells only, flat random colours, no AA) for the photo overlay
#   'look' cameras = eyeballed matches to photos without a solve, and close-ups of the fairing tip
#   blender -b <main.blend> --python _dfp_view.py -- <views.json> <out dir> <views|all>
import bpy, sys, os, json, math, time, traceback
import numpy as np
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; VJ, OUT, SEL = a[0], a[1], a[2]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'t0': time.strftime('%H:%M:%S'), 'src': D.filepath, 'renders': []}
try:
    V = json.load(open(VJ))
    sc.frame_set(0)
    for o in D.objects:
        if o.type == 'LIGHT': o.hide_render = True
    w = D.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.62, 0.70, 0.80, 1); bg.inputs['Strength'].default_value = 0.85
    sun = D.objects.new('SUN', D.lights.new('SUN', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 4.5; sun.data.angle = math.radians(2)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    sun2 = D.objects.new('SUN2', D.lights.new('SUN2', 'SUN')); sc.collection.objects.link(sun2); sun2.data.energy = 1.6; sun2.data.angle = math.radians(8)
    sun2.rotation_euler = (math.radians(60), 0, math.radians(145))
    sun3 = D.objects.new('SUN3', D.lights.new('SUN3', 'SUN')); sc.collection.objects.link(sun3); sun3.data.energy = 0.0; sun3.data.angle = math.radians(10)
    sun3.rotation_euler = (math.radians(180 - 35), 0, math.radians(20))   # r3: from below (underside views)
    cd = D.cameras.new('RC'); cam = D.objects.new('RC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.05; cd.clip_end = 2000
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0
    SHELL = ('FUS_Fuselage', 'FUS_DorsalQuad', 'FUS_BellyQuad', 'FUS_Radome', 'EMP_DorsalFin', 'EMP_Fin', 'EMP_Rudder', 'EMP_HT', 'EMP_Elevator',
             'WING_Main', 'WING_Flap', 'NAC_', 'PYL_', 'EMP_VentralStrake')
    shells = [o for o in D.objects if o.type == 'MESH' and not o.hide_render and o.name.startswith(SHELL)]
    vis0 = {o.name: o.hide_render for o in D.objects}
    def set_beauty():
        sc.render.engine = 'BLENDER_EEVEE'
        try: sc.eevee.taa_render_samples = 48
        except Exception: pass
        sc.view_settings.view_transform = 'AgX'
        for lk in ('AgX - Medium High Contrast', 'Medium High Contrast'):
            try: sc.view_settings.look = lk; break
            except Exception: pass
        sc.render.film_transparent = False
        for o in D.objects: o.hide_render = vis0.get(o.name, o.hide_render)
    def set_id():
        sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
        sh.light = 'FLAT'; sh.color_type = 'RANDOM'; sh.show_cavity = False; sh.show_object_outline = False
        sc.display.render_aa = 'OFF'; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.render.film_transparent = True
        keep = {o.name for o in shells}
        for o in D.objects:
            if o.type == 'MESH': o.hide_render = o.name not in keep
    for vn, v in V.items():
        if SEL != 'all' and vn not in SEL.split(','): continue
        if v['type'] == 'cv2':
            J = json.load(open(v['cam'])); p = J['p']; W, H = J['W'], J['H']
            import mathutils
            rv = Vector(p[0:3]); th = rv.length; Rm = Matrix.Rotation(th, 3, rv.normalized()) if th > 1e-12 else Matrix.Identity(3)
            t = Vector(p[3:6]); C = -(Rm.transposed() @ t)
            Rbc = Rm.transposed() @ Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1)))
            cam.matrix_world = Matrix.Translation(C) @ Rbc.to_4x4()
            cd.lens = p[6] * 36.0 / W; cd.shift_x = 0; cd.shift_y = 0
            sc.render.resolution_x, sc.render.resolution_y = W, H
        else:
            W, H = v.get('W', 1600), v.get('H', 1000); C = Vector(v['C']); T = Vector(v['T'])
            q = (T - C).to_track_quat('-Z', 'Y'); cam.rotation_mode = 'QUATERNION'; cam.matrix_world = Matrix.Translation(C) @ q.to_matrix().to_4x4()
            if v.get('roll'): cam.matrix_world = cam.matrix_world @ Matrix.Rotation(math.radians(v['roll']), 4, 'Z')
            cd.lens = 36.0 / (2 * math.tan(math.radians(v['hfov']) / 2)); cd.shift_x = 0; cd.shift_y = 0
            sc.render.resolution_x, sc.render.resolution_y = W, H
        sc.render.resolution_percentage = 100
        sun3.data.energy = float(v.get('under', 0.0))
        hid = [o for o in D.objects if v.get('hide') and o.name.startswith(tuple(v['hide'])) and not o.hide_render]
        for o in hid: o.hide_render = True; vis0[o.name] = True
        if v.get('mode') == 'wb':   # r2: shape-reading render (studio light, cavity, outline, soft shadow) for the close-ups
            for o in D.objects: o.hide_render = vis0.get(o.name, o.hide_render)
            sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
            sh.light = 'STUDIO'; sh.color_type = 'SINGLE'; sh.single_color = (0.80, 0.81, 0.83); sh.show_cavity = True; sh.cavity_type = 'BOTH'
            sh.show_object_outline = True; sh.object_outline_color = (0.15, 0.15, 0.18); sh.show_shadows = True; sh.shadow_intensity = 0.35
            sh.show_specular_highlight = True; sc.display.render_aa = '16'; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
            sc.render.film_transparent = False; sc.world.color = (0.42, 0.46, 0.52)
            sh.background_type = 'VIEWPORT'; sh.background_color = (0.42, 0.46, 0.52)
        else: set_beauty()
        t1 = time.time()
        sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
        sc.render.filepath = os.path.join(OUT, 'dfp_%s.png' % vn); bpy.ops.render.render(write_still=True)
        R['renders'].append([vn, 'beauty', round(time.time() - t1, 1)])
        if v['type'] == 'cv2' or v.get('id'):
            set_id(); sc.render.image_settings.color_mode = 'RGBA'
            sc.render.filepath = os.path.join(OUT, 'dfp_%s_id.png' % vn); bpy.ops.render.render(write_still=True)
            R['renders'].append([vn, 'id'])
        for o in hid: o.hide_render = False; vis0[o.name] = False
        json.dump(R, open(os.path.join(OUT, '_dfp_report.json'), 'w'), indent=1)
    set_beauty()
    R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(os.path.join(OUT, '_dfp_report.json'), 'w'), indent=1)
print('DFP_DONE', R.get('ok'))
