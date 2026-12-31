# glareshield corner diagnostics (Workbench, random object colours so the pieces can be told apart); writes _gsd_<view>.png
import bpy, math, os
from mathutils import Vector
OUT = r"C:\dev\do328jet\blender"
scn = bpy.context.scene
keep = dict(eng=scn.render.engine, rx=scn.render.resolution_x, ry=scn.render.resolution_y, cam=scn.camera, fp=scn.render.filepath)
scn.render.engine = 'BLENDER_WORKBENCH'
sh = scn.display.shading; old_ct = sh.color_type; sh.light = 'STUDIO'; sh.color_type = globals().get('COLOR', 'OBJECT'); sh.show_cavity = True
scn.render.resolution_x, scn.render.resolution_y = 1400, 1000
hid = []
for o in bpy.data.objects:
    if o.type == 'MESH' and not o.hide_render and (o.name.startswith(('GLASS_', 'CUT', 'REF_', 'BAKE_', 'BP_')) or o.name.endswith('_Click')):
        o.hide_render = True; hid.append(o)
cam = bpy.data.objects.get("_gsdCam") or bpy.data.objects.new("_gsdCam", bpy.data.cameras.new("_gsdCam"))
if cam.name not in scn.collection.objects: scn.collection.objects.link(cam)
scn.camera = cam; cam.data.clip_start = 0.01; cam.data.clip_end = 50
def shot(name, loc, tgt, lens):
    cam.location = Vector(loc); d = Vector(tgt)-Vector(loc); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    scn.render.filepath = os.path.join(OUT, "_gsd_%s.png" % name); bpy.ops.render.render(write_still=True)
VIEWS = globals().get('VIEWS') or {
    'seat_corner': ((0.436, 4.15, 3.00), (0.72, 3.35, 2.80), 45),
    'above_corner': ((0.55, 3.75, 3.20), (0.68, 3.30, 2.80), 30),
    'below_corner': ((0.45, 3.85, 2.60), (0.70, 3.35, 2.76), 30),
    'top_deck': ((0.0, 4.4, 3.45), (0.0, 3.2, 2.80), 20),
}
for k, (l, t, ln) in VIEWS.items(): shot(k, l, t, ln)
for o in hid: o.hide_render = False
sh.color_type = old_ct; scn.render.engine = keep['eng']; scn.render.resolution_x = keep['rx']; scn.render.resolution_y = keep['ry']
scn.camera = keep['cam']; scn.render.filepath = keep['fp']
bpy.data.objects.remove(cam)
result = {'done': list(VIEWS)}
