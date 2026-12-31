# GSE review renders (background, read only, never saved): the candidate with the GPU / ACU, external power door and LP ground-air door in
# their OPEN pose (end of their own actions), the LP bayonet cover hidden (as when connected).  Workbench, our model only.
#   blender -b <gse.blend> --python gse_views.py -- <views.json> <out dir> [nogse]
import bpy, sys, math, os, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; V = json.load(open(a[0])); OUT = a[1]; NOGSE = len(a) > 2 and a[2] == 'nogse'; os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; O = bpy.data.objects
pose = {}
for n in ('DOOR_LPAir_R', 'FUS_ExtPwrDoor'):
    o = O.get(n)
    if o and o.animation_data and o.animation_data.action and not NOGSE:
        sc.frame_set(int(o.animation_data.action.frame_range[1])); pose[n] = o.matrix_world.copy()
sc.frame_set(0)
for n, m in pose.items(): O[n].animation_data_clear(); O[n].matrix_world = m
for o in O:
    if o.name == 'INT_EnvOccluder' or (NOGSE and o.name.startswith('GSE_')) or any(c.name.startswith('REF_') for c in o.users_collection): o.hide_render = True
if not NOGSE and 'BAY_LPAir_Cover' in O: O['BAY_LPAir_Cover'].hide_render = True
cd = bpy.data.cameras.new('GSE_View'); cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.02; cd.clip_end = 200
cam = bpy.data.objects.new('GSE_View', cd); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_percentage = 100
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.show_object_outline = True; sh.show_shadows = False; sc.display.render_aa = '8'
for v in V:
    cd.angle = math.radians(v.get('fov', 50)); sc.render.resolution_x = v.get('w', 1280); sc.render.resolution_y = v.get('h', 800)
    e = Vector(v['eye']); d = (Vector(v['tgt']) - e).normalized()
    cam.location = e; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = d.to_track_quat('-Z', 'Y')
    sc.render.filepath = os.path.join(OUT, v['n'] + '.png'); bpy.ops.render.render(write_still=True); print('VIEW', v['n'])
print('GSE_VIEWS_DONE', list(pose))
