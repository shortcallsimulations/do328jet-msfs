# v1.28 review renders (Workbench, material colours, studio light) of a .blend: A-post foot from the crew eyes, EFB hidden.
#   blender -b <blend> --factory-startup --python _v128_rend.py -- <out dir> <tag>
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG = a[0], a[1]; os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
for o in bpy.data.objects:
    if any(k in o.name.upper() for k in ('EFB',)): o.hide_render = True
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = False; sh.show_object_outline = False; sh.show_specular_highlight = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1400, 900, 100
sc.render.film_transparent = False; sc.world.color = (0.55, 0.62, 0.7) if sc.world else None
cam_data = bpy.data.cameras.new('v128cam'); cam = bpy.data.objects.new('v128cam', cam_data); sc.collection.objects.link(cam); sc.camera = cam
cam_data.clip_start = 0.01; cam_data.clip_end = 100
V = {'capt': ((0.466, 4.15, 3.163), (0.70, 3.47, 2.92), 50), 'capt_low': ((0.42, 4.02, 3.02), (0.72, 3.48, 2.90), 45),
     'fo': ((-0.466, 4.15, 3.163), (-0.70, 3.47, 2.92), 50), 'junc': ((0.52, 3.80, 3.00), (0.70, 3.50, 2.91), 35),
     'wide': ((-0.044, 4.275, 3.103), (0.0, 3.3, 2.95), 95),
     'down': ((0.55, 3.75, 3.15), (0.78, 3.48, 2.80), 45), 'inb': ((0.30, 3.70, 2.95), (0.75, 3.48, 2.82), 45),
     'fo_junc': ((-0.52, 3.80, 3.00), (-0.70, 3.50, 2.88), 40)}
for k, (e, t, fov) in V.items():
    e, t = Vector(e), Vector(t); cam.location = e; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
    cam_data.angle = math.radians(fov)
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{k}.png'); bpy.ops.render.render(write_still=True)
open(os.path.join(OUT, f'_{TAG}_done.txt'), 'w').write('ok')
