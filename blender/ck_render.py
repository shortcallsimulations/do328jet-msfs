# DO328JET - cockpit preview renders (Workbench).  exec() after build_cockpit.py; set SHOTS = [...] to choose.
import bpy, math, os
from mathutils import Vector, Euler
OUT = r"C:\dev\do328jet_model\previews"
scn = bpy.context.scene
scn.render.engine = 'BLENDER_WORKBENCH'
sh = scn.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'WORLD'; sh.show_shadows = False
sh.show_specular_highlight = True
scn.render.film_transparent = False; scn.render.resolution_percentage = 100
cam = bpy.data.objects.get("PrevCam")
if cam is None:
    cam = bpy.data.objects.new("PrevCam", bpy.data.cameras.new("PrevCam")); scn.collection.objects.link(cam)
scn.camera = cam
def _go(name, res):
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.filepath = os.path.join(OUT, name+".png"); bpy.ops.render.render(write_still=True); return scn.render.filepath
def persp(name, loc, rot_deg, lens, res=(1600, 1000), clip=0.01):
    cam.data.type = 'PERSP'; cam.data.lens = lens; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36
    cam.data.clip_start = clip; cam.data.clip_end = 100
    cam.location = Vector(loc); cam.rotation_mode = 'XYZ'; cam.rotation_euler = Euler([math.radians(a) for a in rot_deg])
    return _go(name, res)
def look(name, loc, target, lens, res=(1600, 1000), clip=0.01):
    cam.data.type = 'PERSP'; cam.data.lens = lens; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36
    cam.data.clip_start = clip; cam.data.clip_end = 100
    cam.location = Vector(loc); d = Vector(target)-Vector(loc); cam.rotation_mode = 'XYZ'
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return _go(name, res)
def ortho(name, loc, rot_deg, scale, clip_start, res=(1600, 1000)):
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = scale; cam.data.clip_start = clip_start; cam.data.clip_end = 100
    cam.location = Vector(loc); cam.rotation_mode = 'XYZ'; cam.rotation_euler = Euler([math.radians(a) for a in rot_deg])
    return _go(name, res)
HIDE = ["GLASS_Cockpit"]
_h = {}
for n in HIDE:
    o = bpy.data.objects.get(n)
    if o: _h[n] = o.hide_render; o.hide_render = True
done = []
SHOTS = globals().get('SHOTS', ['photo1', 'eyeL', 'side', 'plan'])
if 'photo1' in SHOTS:   # camera solved on "cockpit.jpg" (1220 x 806 at 2x): STA 4.553, WL 3.259, 31.1 deg down, f 630 px
    done.append(persp("ck_photo1", (0.0, 4.553, 3.259), (90-31.1, 0, 180), 630/1220*36, res=(1220, 806)))
if 'eyeL' in SHOTS:
    done.append(persp("ck_eyeL", (0.50, 3.94, 3.08), (90-14, 0, 180), 16, res=(1600, 1000)))
if 'side' in SHOTS:     # section at BL +0.53 looking from the left (inboard)
    done.append(ortho("ck_side", (3.0, 3.55, 2.62), (90, 0, 90), 3.0, 3.0-0.53))
if 'plan' in SHOTS:     # plan below WL 3.0
    done.append(ortho("ck_plan", (0.0, 3.55, 6.0), (0, 0, 90), 3.3, 6.0-3.0))
if 'front' in SHOTS:    # looking forward from the partition, section at STA 4.30
    done.append(ortho("ck_front", (0.0, 9.0, 2.65), (90, 0, 180), 2.6, 9.0-4.30))
for n, v in _h.items(): bpy.data.objects[n].hide_render = v
result = {"done": done}
