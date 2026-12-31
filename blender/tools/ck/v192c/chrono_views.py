# glareshield chronometer review renders (read-only, background Workbench): blender -b <blend> --python chrono_views.py -- <out_dir> <tag>
import bpy, sys, os
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG = a[0], a[1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
for o in D.objects:
    if o.name.startswith(('COLLISION_', 'REF_')): o.hide_render = True
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = False
sh.show_shadows = False; sc.display.render_aa = '16'; sc.render.resolution_percentage = 100; sh.background_type = 'VIEWPORT'; sh.background_color = (0.1, 0.1, 0.12)
cd = D.cameras.new('RVC'); cam = D.objects.new('RVC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.005; cd.clip_end = 20
def shot(name, eye, tgt, lens, w=1200, h=900):
    cam.location = Vector(eye); cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = lens; sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{name}.png'); bpy.ops.render.render(write_still=True)
EYE = (0.55, 4.25, 3.10)                                                  # captain's eye (approx.)
shot('capt_to_R', EYE, (-0.302, 3.460, 2.921), 260)                       # the F/O clock from the LH seat (oblique)
shot('capt_to_L', EYE, (0.302, 3.460, 2.921), 260)
shot('close_R', (-0.30, 3.62, 2.985), (-0.302, 3.460, 2.921), 45)
shot('side_R', (-0.36, 3.50, 2.95), (-0.302, 3.462, 2.922), 60)           # grazing, to see the LCD standing off the plate
print('CHRONO_VIEWS_DONE')
