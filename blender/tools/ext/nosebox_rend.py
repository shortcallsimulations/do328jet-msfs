# nose box hunt: Workbench renders of the nose with the environment occluder (red) and interior parts (yellow) visible through the skin
# exec in Blender with g['JOBS'] = [(name, cam_loc, target, lens_mm)], g['MODE'] in ('occ', 'int')
import bpy, os, math
from mathutils import Vector
scn = bpy.context.scene; sh = scn.display.shading
OUT = r"C:\dev\do328jet\blender\tex\nosebox"; os.makedirs(OUT, exist_ok=True)
save = dict(cam=scn.camera, rx=scn.render.resolution_x, ry=scn.render.resolution_y, ct=sh.color_type, light=sh.light, fp=scn.render.filepath,
            cull=sh.show_backface_culling, xray=sh.show_xray, pct=scn.render.resolution_percentage)
occ = bpy.data.objects['INT_EnvOccluder']
cols = {}
def interior(o):
    return any(c.name.startswith(('INT', 'CKPT', 'CAB')) for c in o.users_collection) or o.name.startswith(('INT_', 'CKPT_'))
for o in bpy.data.objects:
    if o.type == 'MESH':
        cols[o.name] = tuple(o.color)
        o.color = (1, 0, 0, 1) if o == occ else ((1, 0.85, 0, 1) if (MODE == 'int' and interior(o)) else (0.85, 0.85, 0.85, 1))
sh.color_type = 'OBJECT'; sh.light = 'STUDIO'; sh.show_backface_culling = False; sh.show_xray = False
scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = 1600, 1000, 100
cam = bpy.data.objects.get('NoseBoxCam')
if not cam:
    cam = bpy.data.objects.new('NoseBoxCam', bpy.data.cameras.new('NoseBoxCam')); scn.collection.objects.link(cam)
scn.camera = cam
done = []
try:
    for name, loc, tgt, lens in JOBS:
        cam.location = Vector(loc); d = Vector(tgt) - Vector(loc)
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens; cam.data.clip_start = 0.01
        scn.render.filepath = os.path.join(OUT, name + '_' + MODE + '.png'); bpy.ops.render.render(write_still=True); done.append(scn.render.filepath)
finally:
    for o in bpy.data.objects:
        if o.name in cols: o.color = cols[o.name]
    scn.camera = save['cam']; scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = save['rx'], save['ry'], save['pct']
    sh.color_type = save['ct']; sh.light = save['light']; sh.show_backface_culling = save['cull']; sh.show_xray = save['xray']; scn.render.filepath = save['fp']
    bpy.data.objects.remove(cam, do_unlink=True)
result = {'done': done}
