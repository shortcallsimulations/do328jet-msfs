# DO328JET v0.85 pedestal Dzus review renders (background, nothing saved).  args after '--': OUT_DIR TAG
import bpy, math, os, sys, json
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
OUT, TAG = argv[0], argv[1]
os.makedirs(OUT, exist_ok=True)
D = bpy.data
T = r"C:\dev\do328jet\blender\tools\ck\v085p"; CJ = os.path.join(T, '_v085p_cams.json')
def look(name, eye, tgt, fov, W=1400, H=1000):
    eye, tgt = Vector(eye), Vector(tgt)
    f = (tgt - eye).normalized(); up = Vector((0, 0, 1))
    if abs(f.dot(up)) > 0.98: up = Vector((0, -1, 0))
    x = f.cross(up).normalized(); y = f.cross(x).normalized()
    fpx = (W / 2) / math.tan(math.radians(fov) / 2)
    return {'name': name, 'R': [list(x), list(y), list(f)], 'C': list(eye), 'f': fpx, 'W': W, 'H': H, 'cx': 0.0, 'cy': 0.0, 'clip': 0.01, 'clip_end': 20}
if os.path.exists(CJ):
    BASE = json.load(open(CJ))
else:
    old = {c['name']: c for c in json.load(open(r"C:\dev\do328jet\blender\tools\ck\v084n\_v084n_cams.json"))}
    BASE = [old[k] for k in ('ped_sel', 'ped_aft', 'ped_audio', 'ped_sel_wide', 'ped_aft_wide') if k in old]
    BASE.append(look('ped_overview', (0.0, 4.30, 3.10), (0.0, 3.56, 2.40), 40))
    BASE.append(look('ped_aft_top', (-0.05, 3.95, 2.75), (-0.06, 3.76, 2.30), 30))
    def close(name, c, n, side=(0.03, 0, 0), dist=0.14, fov=9):
        c = Vector(c); n = Vector(n).normalized(); BASE.append(look(name, c + n * dist + Vector(side), c, fov))
    close('cdu_dzus', (-0.066, 3.2206, 2.5523), (0, 0.6, 0.8))
    close('elt_dzus', (-0.1421, 3.7445, 2.3076), (0, 0.287, 0.958))
    close('blank_c_dzus', (0.0643, 3.4177, 2.4122), (0, 0.6, 0.8))
    json.dump(BASE, open(CJ, 'w'), indent=1)
CAMS = [dict(c, name='%s_%s' % (c['name'], TAG)) for c in BASE]
g = {'__name__': '__main__', 'CAMS': CAMS, 'OUT': OUT, 'MODES': ['mat'], 'HIDE': ['CAB_FCD_Door', 'CAB_PartitionFwd', 'CAB_PartitionFwdTrim', 'CAB_BulkheadEntranceL']}
exec(open(r"C:\dev\do328jet\blender\tools\ck\cr\rend_photocam_far.py", encoding='utf-8').read(), g)
print('V085P_REND_DONE', TAG, len(CAMS))
