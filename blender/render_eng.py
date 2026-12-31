# DO328JET - preview renders of the engine installation (Workbench). exec() in Blender, then call shots.
import bpy, math, os
from mathutils import Vector, Matrix
OUT = r"C:\dev\do328jet_model\previews"
scn = bpy.context.scene
scn.render.engine = 'BLENDER_WORKBENCH'
sh = scn.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
sh.show_cavity = True; sh.cavity_type = 'WORLD'; sh.show_shadows = False
sh.show_specular_highlight = True
scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = 1600, 1000, 100
scn.render.film_transparent = False
cam = bpy.data.objects.get("PrevCam")
if cam is None:
    cam = bpy.data.objects.new("PrevCam", bpy.data.cameras.new("PrevCam")); scn.collection.objects.link(cam)
scn.camera = cam
cam.data.clip_start = 0.02; cam.data.clip_end = 200
def shot(name, loc, target, lens=50):
    cam.location = Vector(loc); d = Vector(target)-Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    scn.render.filepath = os.path.join(OUT, name+".png")
    bpy.ops.render.render(write_still=True)
    return scn.render.filepath
DOORS = [("NAC_CowlDoorL_L", -100), ("NAC_CowlDoorR_L", 100), ("NAC_CowlDoorL_R", -100), ("NAC_CowlDoorR_R", 100)]
def doors(open_=True):
    for n, ang in DOORS:
        o = bpy.data.objects.get(n)
        if o is None: continue
        a = math.radians(ang if open_ else -ang)
        o.matrix_world = o.matrix_world @ Matrix.Rotation(a, 4, 'X')
    bpy.context.view_layer.update()
