# v0.64 overhead comparison renders: straight-on orthographic views of overhead sub-panels (Workbench, material colours, no culling)
# + optional perspective views.  JOBS: list of dict(name, panel | cam=(C, T, up, fov), w, h, res, out); writes OUT_DIR\_rend.json
import bpy, json, math, os, time
from mathutils import Vector, Matrix
OUT_DIR = globals().get('OUT_DIR', r"C:\dev\do328jet\blender\tex\oh64")
JOBS = globals().get('JOBS', [])
os.makedirs(OUT_DIR, exist_ok=True)
sc = bpy.context.scene; R = sc.render; D = sc.display.shading
SAVE = dict(engine=R.engine, rx=R.resolution_x, ry=R.resolution_y, pct=R.resolution_percentage, cam=sc.camera, fp=R.filepath,
            light=D.light, ct=D.color_type, cull=D.show_backface_culling, sh=D.show_shadows, cav=D.show_cavity, xr=D.show_xray,
            ff=R.image_settings.file_format, cm=R.image_settings.color_mode)
R.engine = 'BLENDER_WORKBENCH'; D.light = 'STUDIO'; D.color_type = 'MATERIAL'; D.show_backface_culling = False
D.show_shadows = False; D.show_cavity = False; D.show_xray = False; R.resolution_percentage = 100
R.image_settings.file_format = 'PNG'; R.image_settings.color_mode = 'RGB'
cd = bpy.data.cameras.get('_OH64CAM') or bpy.data.cameras.new('_OH64CAM')
co = bpy.data.objects.get('_OH64CAM') or bpy.data.objects.new('_OH64CAM', cd)
if co.name not in sc.collection.objects: sc.collection.objects.link(co)
sc.camera = co; out = {}
HR = {}                                                   # objects hidden in the viewport (lit twins, click spots) stay out of the render
for o in sc.objects:
    try:
        if o.hide_get() and not o.hide_render: HR[o.name] = True; o.hide_render = True
    except Exception: pass
for j in JOBS:
    if 'panel' in j:
        M = bpy.data.objects[j['panel']].matrix_world
        cd.type = 'ORTHO'; w, h = j['w']*1.04, j['h']*1.04; cd.ortho_scale = max(w, h)
        R.resolution_x, R.resolution_y = (j['res'], int(j['res']*h/w)) if w >= h else (int(j['res']*w/h), j['res'])
        R3 = M.to_3x3().normalized(); co.matrix_world = Matrix.Translation(M @ Vector((j.get('dx', 0), j.get('dy', 0), 0.25))) @ R3.to_4x4()
        cd.clip_start = 0.01; cd.clip_end = 1.0
    else:
        C, T, up, fov = Vector(j['cam'][0]), Vector(j['cam'][1]), Vector(j['cam'][2]), j['cam'][3]
        f = (T-C).normalized(); r = f.cross(up).normalized(); u = r.cross(f)
        co.matrix_world = Matrix(((r.x, u.x, -f.x, C.x), (r.y, u.y, -f.y, C.y), (r.z, u.z, -f.z, C.z), (0, 0, 0, 1)))
        cd.type = 'PERSP'; cd.angle = math.radians(fov); cd.clip_start = 0.005; cd.clip_end = 20
        R.resolution_x, R.resolution_y = j.get('rx', 1600), j.get('ry', 1200)
    # optional temporary pose (e.g. guards open): {obj: rotation_euler.x radians}
    old = {}
    for n, ang in j.get('pose', {}).items():
        o = bpy.data.objects.get(n)
        if o: old[n] = tuple(o.rotation_euler); o.rotation_euler.x = ang
    for n, ang in j.get('rotz', {}).items():                                   # knobs: rotation about their own Z
        o = bpy.data.objects.get(n)
        if o: old[n] = tuple(o.rotation_euler); o.rotation_euler.z = ang
    R.filepath = os.path.join(OUT_DIR, j['out']); bpy.ops.render.render(write_still=True)
    for n, e in old.items(): bpy.data.objects[n].rotation_euler = e
    out[j['out']] = [R.resolution_x, R.resolution_y]
sc.camera = SAVE['cam']; R.engine = SAVE['engine']; R.resolution_x, R.resolution_y = SAVE['rx'], SAVE['ry']; R.filepath = SAVE['fp']
D.light, D.color_type, D.show_backface_culling, D.show_shadows, D.show_cavity, D.show_xray = SAVE['light'], SAVE['ct'], SAVE['cull'], SAVE['sh'], SAVE['cav'], SAVE['xr']
R.image_settings.file_format = SAVE['ff']; R.image_settings.color_mode = SAVE['cm']
for n in HR:
    o = bpy.data.objects.get(n)
    if o: o.hide_render = False
bpy.data.objects.remove(co); json.dump(out, open(os.path.join(OUT_DIR, '_rend.json'), 'w'))
