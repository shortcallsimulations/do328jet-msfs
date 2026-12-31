# quadrant close-up renders (Workbench, material colours) - g['JOBS'] = [(name, cam_loc, target, lens_mm)], g['TAG']
import bpy, os
from mathutils import Vector
scn = bpy.context.scene; sh = scn.display.shading
OUT = r"C:\dev\do328jet\blender\tex\quad"; os.makedirs(OUT, exist_ok=True)
save = dict(cam=scn.camera, rx=scn.render.resolution_x, ry=scn.render.resolution_y, ct=sh.color_type, light=sh.light, fp=scn.render.filepath,
            cull=sh.show_backface_culling, pct=scn.render.resolution_percentage, shadow=sh.show_shadows, cav=sh.show_cavity)
sh.color_type = 'MATERIAL'; sh.light = 'STUDIO'; sh.show_backface_culling = True; sh.show_shadows = True; sh.show_cavity = True
scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = 1600, 1000, 100
cam = bpy.data.objects.new('QuadCam', bpy.data.cameras.new('QuadCam')); scn.collection.objects.link(cam); scn.camera = cam
done = []
try:
    for name, loc, tgt, lens in JOBS:
        cam.location = Vector(loc); d = Vector(tgt) - Vector(loc)
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens; cam.data.clip_start = 0.005
        scn.render.filepath = os.path.join(OUT, name + '_' + TAG + '.png'); bpy.ops.render.render(write_still=True); done.append(scn.render.filepath)
finally:
    scn.camera = save['cam']; scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = save['rx'], save['ry'], save['pct']
    sh.color_type = save['ct']; sh.light = save['light']; sh.show_backface_culling = save['cull']; scn.render.filepath = save['fp']
    sh.show_shadows = save['shadow']; sh.show_cavity = save['cav']
    bpy.data.objects.remove(cam, do_unlink=True)
result = {'done': done}
