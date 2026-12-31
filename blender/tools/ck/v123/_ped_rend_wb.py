# DO328JET v1.23 - pedestal cover review renders, WORKBENCH (geometry review; safe while the sim holds the GPU), main file read-only.
#   blender -b <file.blend> --factory-startup --python _ped_rend_wb.py -- <views.json> <out_dir> <tag>
#   views: [{"name", "cam": [x,y,z], "tgt": [x,y,z], "lens", "W", "H", "poses": {"<object>": rot_x_deg}, "xray": bool}]
import bpy, sys, os, json, math, traceback
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; V = json.load(open(a[0])); OUT = a[1]; TAG = a[2]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'done': []}
try:
    sc.frame_set(0)
    for o in D.objects:
        if o.animation_data: o.animation_data.action = None
        if (o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_')) or o.name.endswith('_Lit') or 'Click' in o.name
                or o.name.startswith('INT_EnvOccluder') or o.type == 'LIGHT'):
            o.hide_render = True
    for c in D.collections:
        if c.name.startswith('EXT'): c.hide_render = True
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.show_object_outline = False; sh.show_specular_highlight = True
    sc.view_settings.view_transform = 'Standard'
    cd = D.cameras.new('PRC'); cam = D.objects.new('PRC', cd); sc.collection.objects.link(cam); sc.camera = cam
    rest = {}
    for v in V['views']:
        for n, deg in rest.items(): D.objects[n].rotation_euler.x = deg
        rest = {}
        for n, deg in v.get('poses', {}).items():
            o = D.objects[n]; rest[n] = o.rotation_euler.x; o.rotation_euler.x = math.radians(deg)
        sh.show_xray = bool(v.get('xray', False)); sh.xray_alpha = 0.35
        C, T = Vector(v['cam']), Vector(v['tgt'])
        q = (T - C).to_track_quat('-Z', 'Y'); M = q.to_matrix().to_4x4(); M.translation = C
        cam.matrix_world = M; cd.lens = float(v.get('lens', 30)); cd.sensor_width = 36; cd.clip_start = 0.005; cd.clip_end = 20
        sc.render.resolution_x, sc.render.resolution_y = int(v.get('W', 1400)), int(v.get('H', 1000)); sc.render.resolution_percentage = 100
        sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, v['name'])); bpy.ops.render.render(write_still=True)
        R['done'].append(v['name'])
    R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-2500:]
json.dump(R, open(os.path.join(OUT, '_rend_%s.json' % TAG), 'w'), indent=1); print('PED_REND', R.get('ok'))
