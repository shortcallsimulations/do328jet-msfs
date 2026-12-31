# AC receptacle r1 review renders (background, read only, never saved).  Workbench, our model only; textured views put the default
# livery's fuselage albedo (package texture DO328_FUS_ALBD) on M_Blockout through UV_TEX for this session only.
#   blender -b <blend> --python acr_views.py -- <views.json> <out dir> <mode: before | closed | open | manual> <texture png>
#   before = the main as it is; closed = candidate, door shut, no GSE; open = candidate with our GPU connected (both doors open, plug in);
#   manual = candidate, AC door opened by hand (no GPU): receptacle pins visible
import bpy, sys, math, os, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; V = json.load(open(a[0])); OUT = a[1]; MODE = a[2]; TEX = a[3]; os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; O = bpy.data.objects
OPEN = ['FUS_AcPwrDoor'] + (['FUS_ExtPwrDoor'] if MODE == 'open' else []) if MODE in ('open', 'manual') else []
pose = {}
for n in OPEN:
    o = O.get(n)
    if o and o.animation_data and o.animation_data.action:
        sc.frame_set(int(o.animation_data.action.frame_range[1])); pose[n] = o.matrix_world.copy()
sc.frame_set(0)
for n, m in pose.items(): O[n].animation_data_clear(); O[n].matrix_world = m
for o in O:
    hide = o.name == 'INT_EnvOccluder' or any(c.name.startswith(('REF_', 'BAKE')) for c in o.users_collection)   # BAKE_* = bake sources, not exported
    if o.name.startswith('GSE_') and (MODE != 'open' or o.name.startswith('GSE_ACU')): hide = True
    if o.name == 'FUS_AcPwrRecess' and MODE not in ('open', 'manual'): hide = True
    if hide: o.hide_render = True
img = bpy.data.images.load(TEX, check_existing=True)
m = bpy.data.materials['M_Blockout']; m.use_nodes = True; nt = m.node_tree
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn
bs = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
cd = bpy.data.cameras.new('ACR_View'); cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.02; cd.clip_end = 200
cam = bpy.data.objects.new('ACR_View', cd); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_percentage = 100
sh = sc.display.shading; sh.light = 'STUDIO'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.show_object_outline = False; sh.show_shadows = False; sc.display.render_aa = '8'
done = []
for v in V:
    if MODE not in v['modes']: continue
    sh.color_type = 'TEXTURE' if v.get('tex') else 'MATERIAL'
    cd.angle = math.radians(v.get('fov', 50)); sc.render.resolution_x = v.get('w', 1280); sc.render.resolution_y = v.get('h', 800)
    e = Vector(v['eye']); d = (Vector(v['tgt']) - e).normalized()
    cam.location = e; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = d.to_track_quat('-Z', 'Y')
    sc.render.filepath = os.path.join(OUT, MODE + '_' + v['n'] + '.png'); bpy.ops.render.render(write_still=True); done.append(v['n'])
json.dump({'mode': MODE, 'views': done, 'posed': list(pose), 'tex': TEX}, open(os.path.join(OUT, MODE + '.json'), 'w'))
print('ACR_VIEWS_DONE', MODE, done)
