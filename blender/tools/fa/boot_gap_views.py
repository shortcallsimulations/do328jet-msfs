# Review renders for the pylon boot gap (read-only, background; nothing saved).  -- <out_dir>
import bpy, sys, os
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1:][0]; os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; D = bpy.data; sc.frame_set(0)
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = False
sc.render.resolution_x = 1600; sc.render.resolution_y = 1000; sc.render.resolution_percentage = 100; sc.display.render_aa = '8'
cd = D.cameras.new('BG'); cam = D.objects.new('BG', cd); sc.collection.objects.link(cam); sc.camera = cam
def look(eye, tgt, lens):
    cam.location = Vector(eye); cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = 0.02; cd.clip_end = 200
nac = Vector((3.556, 8.6, 3.55)); eye_photo = Vector((13.0, -7.0, 2.12)); d = (eye_photo - nac).normalized()
V = [('photo', nac + d * 11.0, nac, 55),
     ('photo_close', Vector((3.556, 9.17, 3.86)) + d * 4.0, Vector((3.556, 9.17, 3.86)), 60),
     ('front_level', (6.4, -3.0, 3.35), (3.556, 9.3, 3.85), 60),
     ('below_side', (6.2, 7.2, 2.6), (3.556, 9.25, 3.8), 50),
     ('rh_photo', Vector((-3.556, 8.6, 3.55)) + Vector((-d.x, d.y, d.z)) * 11.0, Vector((-3.556, 8.6, 3.55)), 55)]
for n, eye, tgt, lens in V:
    look(eye, tgt, lens); sc.render.filepath = os.path.join(OUT, n + '.png'); bpy.ops.render.render(write_still=True)
print('BOOT_GAP_VIEWS_DONE')
