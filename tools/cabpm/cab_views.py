# Cabin photo pass: named Workbench views of the main model (read only, background) for the shape audit / review sheets.
#   blender -b <main> --python cab_views.py -- <views.json> <out dir>
#   views.json: [{"n": name, "eye": [x,y,z], "tgt": [x,y,z], "fov": deg, "w": px, "h": px, "hide": ["name prefix", ...], "frame": f, "ext": bool}, ...]
import bpy, sys, math, os, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
V = json.load(open(a[0])); OUT = a[1]; os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; sc.frame_set(0)
EXT = ('EXT_Fuselage', 'EXT_Wing', 'EXT_Engine', 'EXT_Tail', 'EXT_Gear')
base_hidden = set()
for o in bpy.data.objects:
    if o.type == 'MESH' and (o.name == 'INT_EnvOccluder' or any(c.name.startswith(EXT) for c in o.users_collection)):
        o.hide_render = True; base_hidden.add(o.name)
cd = bpy.data.cameras.new('PM_View'); cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.01; cd.clip_end = 60
cam = bpy.data.objects.new('PM_View', cd); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_percentage = 100
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.show_object_outline = True; sh.show_shadows = False; sc.display.render_aa = '8'
for v in V:
    sc.frame_set(v.get('frame', 0))                                     # optional animation frame (default 0 = rest)
    for nm in base_hidden: bpy.data.objects[nm].hide_render = not v.get('ext', False)   # 'ext': true = outside view, skins shown
    hid = []
    for o in bpy.data.objects:
        if o.name not in base_hidden and any(o.name.startswith(p) for p in v.get('hide', [])): o.hide_render = True; hid.append(o)
    cd.angle = math.radians(v.get('fov', 80)); sc.render.resolution_x = v.get('w', 960); sc.render.resolution_y = v.get('h', 720)
    e = Vector(v['eye']); d = (Vector(v['tgt']) - e).normalized()
    cam.location = e; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = d.to_track_quat('-Z', 'Y')
    sc.render.filepath = os.path.join(OUT, v['n'] + '.png'); bpy.ops.render.render(write_still=True)
    for o in hid: o.hide_render = False
    print('VIEW', v['n'])
print('CAB_VIEWS_DONE')
