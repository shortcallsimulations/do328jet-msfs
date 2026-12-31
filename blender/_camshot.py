# DO328JET - render the scene (normal Workbench shading) from a solved photo camera.  exec() with CAM = json path, NAME, RES_K (scale)
import bpy, json
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
g = {'SHOTS': []}; exec(open(SCR+r"\xd_render.py", encoding="utf-8").read(), g)
cam = g['cam']
J = json.load(open(CAM)); R = J['R']; C = J['C']; f = J['f']; W, H = J['W'], J['H']; pp = J['pp']
M = Matrix((Vector(R[0]), -Vector(R[1]), -Vector(R[2]))).transposed()
cam.data.type = 'PERSP'; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0; cam.data.lens = f*36.0/W
cam.data.shift_x = -(pp[0]-W/2)/W; cam.data.shift_y = (pp[1]-H/2)/W; cam.data.clip_start = 0.02; cam.data.clip_end = 100
cam.matrix_world = Matrix.Translation(Vector(C)) @ M.to_4x4()
k = globals().get('RES_K', 1.0)
result = {'done': g['_go'](NAME, (int(W*k), int(H*k)))}
