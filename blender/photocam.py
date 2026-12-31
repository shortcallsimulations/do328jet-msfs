# DO328JET - render the model from a solved photo camera (JSON: R rows = camera x-right / y-down / z-forward, C, f px,
# pp, W, H) for edge overlays.  exec() with PHOTO = [(name, json_path), ...]; writes previews\<name>.png
import bpy, math, json, os
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
g = {'SHOTS': []}; exec(open(SCR+r"\xd_render.py", encoding="utf-8").read(), g)
cam = g['cam']; scn = bpy.context.scene
def photo(name, path, hide=()):
    J = json.load(open(path)); R = J['R']; C = J['C']; f = J['f']; W, H = J['W'], J['H']; pp = J['pp']
    xr = Vector(R[0]); yd = Vector(R[1]); zf = Vector(R[2])
    M = Matrix((xr, -yd, -zf)).transposed()             # columns = camera local X, Y, Z in world
    cam.data.type = 'PERSP'; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0
    cam.data.lens = f*36.0/W; dC = Vector(C).length
    cam.data.clip_start = max(0.05, dC-40.0) if dC > 100 else 0.05; cam.data.clip_end = dC+60.0 if dC > 100 else 2000
    cam.data.shift_x = -(pp[0]-W/2)/W; cam.data.shift_y = (pp[1]-H/2)/W
    cam.matrix_world = Matrix.Translation(Vector(C)) @ M.to_4x4()
    hid = []
    for n in hide:
        o = bpy.data.objects.get(n)
        if o and not o.hide_render: o.hide_render = True; hid.append(o)
    out = g['_go'](name, (W, H))
    for o in hid: o.hide_render = False
    return out
done = [photo(n, p) for (n, p) in globals().get('PHOTO', [])]
result = {'done': done}
