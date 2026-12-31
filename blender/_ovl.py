# DO328JET - photo line overlay: render selected objects from a solved photo camera with flat random object colours (clean region
# boundaries for edge overlays).  exec() with CAM = json path, NAME, KEEP = name prefixes to show.
import bpy, json, os, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
g = {'SHOTS': []}; exec(open(SCR+r"\xd_render.py", encoding="utf-8").read(), g)
cam = g['cam']; scn = bpy.context.scene; sh = scn.display.shading
J = json.load(open(CAM)); R = J['R']; C = J['C']; f = J['f']; W, H = J['W'], J['H']; pp = J['pp']
xr = Vector(R[0]); yd = Vector(R[1]); zf = Vector(R[2])
M = Matrix((xr, -yd, -zf)).transposed()
cam.data.type = 'PERSP'; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0; cam.data.lens = f*36.0/W
cam.data.shift_x = -(pp[0]-W/2)/W; cam.data.shift_y = (pp[1]-H/2)/W; cam.data.clip_start = 0.02; cam.data.clip_end = 100
cam.matrix_world = Matrix.Translation(Vector(C)) @ M.to_4x4()
old = (sh.light, sh.color_type, sh.show_cavity, sh.show_specular_highlight, sh.show_object_outline)
sh.light = 'FLAT'; sh.color_type = 'RANDOM'; sh.show_cavity = False; sh.show_specular_highlight = False; sh.show_object_outline = False
hid = []
for o in bpy.data.objects:
    if o.type == 'MESH' and not o.hide_render and not o.name.startswith(tuple(KEEP)):
        o.hide_render = True; hid.append(o)
out = g['_go'](NAME, (W, H))
for o in hid: o.hide_render = False
sh.light, sh.color_type, sh.show_cavity, sh.show_specular_highlight, sh.show_object_outline = old
result = {'done': out}
