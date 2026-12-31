# DO328JET nose 'dip' check - renders of the CURRENT nose (background on the saved main file; nothing is saved).
# Each view twice: Workbench studio light (as Painter / sim shading) and a zebra matcap (reflection lines: a fair surface gives smooth,
# evenly bending stripes; a dip shows as stripes that pinch / kink).  usage: blender -b <main.blend> --python _nd_render.py -- <views.json> <outdir>
import bpy, sys, os, json, math, time, traceback
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index('--') + 1:]; VJ, OUT = argv[0], argv[1]
os.makedirs(OUT, exist_ok=True); T0 = time.time(); rep = {'files': []}
try:
    cfg = json.load(open(VJ)); sc = bpy.context.scene; sc.frame_set(0)
    cd = bpy.data.cameras.new('ND_Cam'); cam = bpy.data.objects.new('ND_Cam', cd); sc.collection.objects.link(cam)
    sc.camera = cam; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.01
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
    sh.show_cavity = False; sh.show_object_outline = False; sh.show_backface_culling = True; sh.show_shadows = False
    sc.render.image_settings.file_format = 'PNG'
    vl = bpy.context.view_layer
    for o in bpy.data.objects:
        if o.get('msfs_env_occluder') or o.hide_get(view_layer=vl) or not o.visible_get(view_layer=vl): o.hide_render = True
    mats = [s for s in bpy.context.preferences.studio_lights if s.type == 'MATCAP']
    rep['matcaps'] = [s.name for s in mats]
    zebra = next((s.name for s in mats if 'check_vertical' in s.name), None) or next((s.name for s in mats if 'check' in s.name), None)
    modes = [('studio', dict(light='STUDIO', color_type='MATERIAL', spec=True))]
    if zebra: modes.append(('zebra', dict(light='MATCAP', color_type='SINGLE', spec=False, matcap=zebra)))
    for mname, m in modes:
        sh.light = m['light']; sh.color_type = m['color_type']; sh.show_specular_highlight = m['spec']
        if m['color_type'] == 'SINGLE': sh.single_color = (0.9, 0.9, 0.9)
        if 'matcap' in m: sh.studio_light = m['matcap']
        for v in cfg['views']:
            eye = Vector(v['eye']); at = Vector(v['at'])
            f = (at - eye).normalized(); r = f.cross(Vector((0, 0, 1)))
            if r.length < 1e-6: r = Vector((1, 0, 0))
            r.normalize(); u = r.cross(f).normalized()
            cam.matrix_world = Matrix(((r.x, u.x, -f.x, eye.x), (r.y, u.y, -f.y, eye.y), (r.z, u.z, -f.z, eye.z), (0, 0, 0, 1)))
            cd.angle = math.radians(v['hfov'])
            sc.render.resolution_x = v.get('w', 1400); sc.render.resolution_y = int(round(v.get('w', 1400) / v['aspect']))
            sc.render.resolution_percentage = 100
            p = os.path.join(OUT, v['name'] + '_' + mname + '.png'); sc.render.filepath = p
            bpy.ops.render.render(write_still=True); rep['files'].append(p)
    rep['ok'] = True
except Exception:
    rep['err'] = traceback.format_exc()[-3000:]
rep['sec'] = round(time.time() - T0, 1)
json.dump(rep, open(os.path.join(OUT, 'nd_report.json'), 'w'), indent=1, default=str)
print('ND render', rep.get('ok'), rep['sec'])
