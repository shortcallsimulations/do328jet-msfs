# DO328JET v0.83c review renders: pose the levers and render the solved photo cameras + latch close-ups (background; nothing saved).
# args after '--': OUT_DIR TAG   (cams / poses JSON live next to this script)
import bpy, json, math, os, sys
from mathutils import Vector
T = r"C:\dev\do328jet\blender\tools\ck\pb5"
argv = sys.argv[sys.argv.index('--') + 1:]
OUT, TAG = argv[0], argv[1]
ONLY = argv[2].split(',') if len(argv) > 2 else None
os.makedirs(OUT, exist_ok=True)
cams = json.load(open(os.path.join(T, 'v083c_cams.json'))); poses = json.load(open(os.path.join(T, 'v083c_poses.json')))
o = bpy.data.objects['CKPT_PED_PBRAKE']; loc0 = o.location.copy()
HIDE = ['CAB_FCD_Door', 'CAB_PartitionFwd', 'CAB_PartitionFwdTrim', 'CAB_BulkheadEntranceL']
PW = [bpy.data.objects['CKPT_PED_PWR_L'], bpy.data.objects['CKPT_PED_PWR_R']]; pw0 = [p.rotation_euler.x for p in PW]
for pose in poses:
    ptag, th, lift, names = pose[:4]
    for p, r0 in zip(PW, pw0): p.rotation_euler.x = math.radians(pose[4]) if len(pose) > 4 else r0
    o.rotation_euler.x = math.radians(th); o.location = loc0
    bpy.context.view_layer.update()
    ax = (o.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    o.location = loc0 + ax * lift
    bpy.context.view_layer.update()
    cs = [dict(c, name='%s_%s_%s' % (c['name'], TAG, ptag)) for c in cams if c['name'] in names and (ONLY is None or c['name'] in ONLY)]
    if not cs: continue
    g = {'__name__': '__main__', 'CAMS': cs, 'OUT': OUT, 'MODES': ['mat'], 'HIDE': HIDE}
    exec(open(r"C:\dev\do328jet\blender\tools\ck\cr\rend_photocam_far.py", encoding='utf-8').read(), g)
print('V083C_REND_DONE', TAG)
