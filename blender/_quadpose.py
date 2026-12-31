# DO328JET v0.40: pose the build_pedestal v4 quadrant levers at clip frames for renders (QPOSE = {node: frame}); QPOSE = {} restores.
# exec() directly (synchronous) with QPOSE in globals.
import bpy, math
from mathutils import Matrix
ns = bpy.app.driver_namespace
LEV = ['CKPT_PED_PWR_L', 'CKPT_PED_PWR_R', 'CKPT_PED_GUST', 'CKPT_PED_PBRAKE', 'CKPT_PED_FLAP', 'CKPT_PED_LDGEMG']
if 'quad_rest' not in ns: ns['quad_rest'] = {n: bpy.data.objects[n].matrix_world.copy() for n in LEV}
R = ns['quad_rest']
def _pw(K, f, j):
    if f <= K[0][0]: return K[0][j]
    for a, b in zip(K[:-1], K[1:]):
        if f <= b[0]: return a[j]+(b[j]-a[j])*(f-a[0])/max(1e-9, b[0]-a[0])
    return K[-1][j]
for n in LEV:
    o = bpy.data.objects[n]; q = list(o['anim_pts']); K = [(q[i], q[i+1], q[i+2]) for i in range(0, len(q), 3)]
    f = QPOSE.get(n)
    o.matrix_world = R[n] if f is None else R[n] @ Matrix.Rotation(math.radians(_pw(K, f, 1)), 4, 'X') @ Matrix.Translation((0.0, 0.0, _pw(K, f, 2)))
if not QPOSE: del ns['quad_rest']
bpy.context.view_layer.update()
