# DO328JET v0.85s seat / click-box review renders (background, nothing saved).  args after '--': OUT TAG EYE_X [LEVER_DEG]
import bpy, math, os, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
OUT, TAG, EX = argv[0], argv[1], float(argv[2]); LDEG = float(argv[3]) if len(argv) > 3 else None
os.makedirs(OUT, exist_ok=True)
D = bpy.data
def look(name, eye, tgt, fov, W=1400, H=1000):
    eye, tgt = Vector(eye), Vector(tgt)
    f = (tgt - eye).normalized(); up = Vector((0, 0, 1))
    if abs(f.dot(up)) > 0.98: up = Vector((0, -1, 0))
    x = f.cross(up).normalized(); y = f.cross(x).normalized()
    fpx = (W / 2) / math.tan(math.radians(fov) / 2)
    return {'name': '%s_%s' % (name, TAG), 'R': [list(x), list(y), list(f)], 'C': list(eye), 'f': fpx, 'W': W, 'H': H, 'cx': 0.0, 'cy': 0.0, 'clip': 0.01, 'clip_end': 20}
p = math.radians(9.2); eye = Vector((EX, 4.150, 3.163))
CAMS = [
    look('seat_top_L', (0.47, 4.62, 3.30), (0.465, 3.45, 2.25), 62),          # above / behind the captain seat (the author's screenshot)
    look('seats_rear', (0.0, 4.95, 3.05), (0.0, 3.45, 2.40), 72),             # both seats from the entrance
    look('pilot_eye', tuple(eye), tuple(eye + Vector((0, -math.cos(p), -math.sin(p)))), 78),   # cameras.cfg Pilot view (eye BL EX)
    look('armrest_out_L', (0.52, 4.10, 2.90), (0.76, 3.97, 2.46), 42),        # outboard armrest vs the side console trim
    look('boot_L', (0.26, 3.80, 2.62), (0.466, 3.33, 2.20), 46),              # column boot round the column foot
    look('quad_cdu', tuple(eye), (0.04, 3.42, 2.45), 26),                     # power levers / CDU bottom row from the pilot eye
]
if LDEG is not None:
    for s in 'LR':
        o = D.objects.get('CKPT_PED_PWR_' + s)
        if o: o.rotation_euler.x = math.radians(LDEG)
    CAMS = [c for c in CAMS if c['name'].startswith('quad_cdu')]
    for c in CAMS: c['name'] = c['name'] + '_%+.0f' % LDEG
vis = D.materials.get('M_ClickVis') or D.materials.new('M_ClickVis'); vis.diffuse_color = (1.0, 0.0, 1.0, 1.0)
for o in D.objects:
    if o.name.startswith('CKPT_PED_PWR_') and o.name.endswith('_Click'):
        o.data.materials.clear(); o.data.materials.append(vis)
bpy.context.view_layer.update()
g = {'__name__': '__main__', 'CAMS': CAMS, 'OUT': OUT, 'MODES': ['mat'], 'HIDE': ['CAB_FCD_Door', 'CAB_PartitionFwd', 'CAB_PartitionFwdTrim', 'CAB_BulkheadEntranceL']}
exec(open(r"C:\dev\do328jet\blender\tools\ck\cr\rend_photocam_far.py", encoding='utf-8').read(), g)
print('V085S_REND_DONE', TAG, len(CAMS))
