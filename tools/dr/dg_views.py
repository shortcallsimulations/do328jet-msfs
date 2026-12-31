# Main-door hinge-end look fix r1: review renders (from asu_views.py) (background, read only, never saved).  Workbench, our model only;
# textured views put the default livery's fuselage albedo (package texture DO328_FUS_ALBD) on M_Blockout through UV_TEX, this session only.
#   blender -b <blend> --python dg_views.py -- <views.json> <out dir> <mode: open | closed | fNN (door frame NN)> <tag: before | after> <texture png>
#   open = main door at frame 100 (every other animation dropped in memory), the decal shown (Exterior.xml shows it while the door is open);
#   closed = frame 0, the decal hidden (as the XML does)
import bpy, sys, math, os, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; V = json.load(open(a[0])); OUT = a[1]; MODE = a[2]; TAG = a[3]; TEX = a[4]; os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; O = bpy.data.objects
sc.frame_set(0)
for o in O:
    if o.name.startswith('DOOR_Main'): continue
    for ad in (o.animation_data, getattr(getattr(o.data, 'shape_keys', None), 'animation_data', None)):
        if ad is not None: ad.action = None
FRM = 100 if MODE == 'open' else (int(MODE[1:]) if MODE.startswith('f') else 0)
sc.frame_set(FRM)
for o in O:
    hide = o.name in ('INT_EnvOccluder', 'FUS_HpAirRecess') or o.name.startswith(('GSE_', 'COLLISION_')) or any(c.name.startswith(('REF_', 'BAKE')) for c in o.users_collection)
    if o.name == 'DOOR_MainGapDecal_L' and MODE != 'open': hide = True
    if hide: o.hide_render = True
img = bpy.data.images.load(TEX, check_existing=True)
m = bpy.data.materials['M_Blockout']; m.use_nodes = True; nt = m.node_tree
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn
bs = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
cd = bpy.data.cameras.new('DG_View'); cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.02; cd.clip_end = 200
cam = bpy.data.objects.new('DG_View', cd); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_percentage = 100
sh = sc.display.shading; sh.light = 'STUDIO'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.show_object_outline = False; sh.show_shadows = False; sc.display.render_aa = '8'
done = []
for v in V:
    if MODE not in v['modes']: continue
    sh.color_type = 'TEXTURE' if v.get('tex', True) else 'MATERIAL'
    cd.angle = math.radians(v.get('fov', 50)); sc.render.resolution_x = v.get('w', 1280); sc.render.resolution_y = v.get('h', 800)
    e = Vector(v['eye']); d = (Vector(v['tgt']) - e).normalized()
    cam.location = e; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = d.to_track_quat('-Z', 'Y')
    sc.render.filepath = os.path.join(OUT, '%s_%s_%s.png' % (TAG, MODE, v['n'])); bpy.ops.render.render(write_still=True); done.append(v['n'])
json.dump({'mode': MODE, 'tag': TAG, 'views': done, 'tex': TEX, 'src': bpy.data.filepath}, open(os.path.join(OUT, '%s_%s.json' % (TAG, MODE)), 'w'))
print('DG_VIEWS_DONE', TAG, MODE, done)
