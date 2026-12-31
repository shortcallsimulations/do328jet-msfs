# r15 review: pose a lever at a clip frame (as msfs_export 2f RXP: W0 @ Rx(deg) @ T(0, 0, lift)) and render with _pm_rend_bg.py
#   blender -b <file.blend> --factory-startup --python _r15_pose_rend.py -- <args.json> <object> <frame>
import bpy, sys, math
from mathutils import Matrix
a = sys.argv[sys.argv.index('--') + 1:]; OBJ, FR = a[1], float(a[2])
o = bpy.data.objects[OBJ]; W0 = o.matrix_world.copy(); q = [float(v) for v in o['anim_pts']]
K = [(q[i], q[i + 1], q[i + 2]) for i in range(0, len(q) - 2, 3)]
def pw(f, j):
    if f <= K[0][0]: return K[0][j]
    for x, y in zip(K[:-1], K[1:]):
        if f <= y[0]: return x[j] + (y[j] - x[j]) * (f - x[0]) / max(1e-9, y[0] - x[0])
    return K[-1][j]
M = W0 @ Matrix.Rotation(math.radians(pw(FR, 1)), 4, 'X') @ Matrix.Translation((0.0, 0.0, pw(FR, 2)))
for c in o.children: pass
o.matrix_world = M
print('POSED', OBJ, FR, pw(FR, 1), pw(FR, 2))
exec(open(r"C:\dev\do328jet\blender\tools\ck\pm\_pm_rend_bg.py", encoding='utf-8').read())
