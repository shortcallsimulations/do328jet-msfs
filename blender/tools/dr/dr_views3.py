# Door-area r3 review renders (read-only, background): open-pose rails from several views, frame 100 (only the door animation is kept,
# in memory), plus two mid-swing frames.   blender -b <blend> --python dr_views3.py -- <out_dir> <tag>
import bpy, sys, os
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG = a[0], a[1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
for o in D.objects:
    if o.name.startswith('DOOR_Main'): continue
    for ad in (o.animation_data, getattr(getattr(o.data, 'shape_keys', None), 'animation_data', None)):
        if ad is not None: ad.action = None
    if o.name.startswith(('COLLISION_', 'REF_', 'INT_EnvOccluder')): o.hide_render = True
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = False
sh.color_type = 'MATERIAL'; sc.display.render_aa = '8'; sc.render.resolution_percentage = 100
sh.background_type = 'VIEWPORT'; sh.background_color = (0.30, 0.33, 0.38)
cd = D.cameras.new('RV3'); cam = D.objects.new('RV3', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02; cd.clip_end = 80
def shot(name, eye, tgt, lens, fr=100, w=1400, h=1050):
    sc.frame_set(fr); cam.location = Vector(eye); cam.rotation_mode = 'XYZ'; cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = lens; sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{name}.png'); bpy.ops.render.render(write_still=True)
shot('ext_34', (4.3, 3.5, 2.0), (1.3, 5.55, 1.85), 24)
shot('ext_aft', (3.7, 7.7, 1.9), (1.3, 5.45, 1.85), 24)
shot('ext_side', (4.6, 5.48, 2.1), (1.2, 5.48, 1.85), 26)
shot('top_step', (2.35, 4.95, 2.35), (1.15, 5.55, 1.75), 22)
shot('cabin_out', (0.05, 5.48, 2.62), (1.6, 5.48, 1.75), 18)
shot('mid86', (4.3, 3.5, 2.0), (1.3, 5.55, 1.85), 24, fr=86)
shot('mid91', (4.3, 3.5, 2.0), (1.3, 5.55, 1.85), 24, fr=91)
print('DR_VIEWS3_DONE')
