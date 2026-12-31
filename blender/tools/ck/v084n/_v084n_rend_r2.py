# DO328JET v0.84 model review N: close-up renders (background, nothing saved).  args after '--': OUT_DIR TAG
# The cameras are computed ONCE (first run = the unmodified copy) with the shared head finder and stored in _v084n_cams.json, so the
# before / after pictures are taken from exactly the same place.
import bpy, bmesh, math, os, sys, json
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
OUT, TAG = argv[0], argv[1]
ONLY = set(argv[2].split(',')) if len(argv) > 2 and argv[2] else None
os.makedirs(OUT, exist_ok=True)
D = bpy.data; mm = 0.001
T = r"C:\dev\do328jet\blender\tools\ck\v084n"
CJ = os.path.join(T, '_v084n_cams.json')
EYE_C, EYE_F = Vector((0.436, 4.15, 3.163)), Vector((-0.436, 4.15, 3.163))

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
    G = {'bpy': bpy, 'bmesh': bmesh, 'Vector': Vector, 'D': D, 'mm': mm}
    exec(open(os.path.join(T, '_v084n_heads.py'), encoding='utf-8').read(), G)
    def heads_w(oname, kind):
        o = D.objects[oname]; me = o.data; mats = [m.name if m else '' for m in me.materials]
        bm = bmesh.new(); bm.from_mesh(me); hs = G['find_heads'](o, bm, mats); bm.free()
        mw = o.matrix_world; R = mw.to_3x3(); out = []
        for h in hs:
            if h['kind'] != kind: continue
            n = (R @ h['n']).normalized(); xa = R @ Vector((1, 0, 0)); xa = (xa - n * xa.dot(n)).normalized()
            out.append((mw @ h['base'], n, xa, h['r']))
        return out
    BASE = []
    def close(name, oname, kind, pick, dist=0.15, side=0.05, fov=9):
        hs = heads_w(oname, kind)
        if not hs: print('NO HEADS', oname, kind); return
        c, n, xa, r = sorted(hs, key=pick)[0]
        BASE.append(look(name, c + n * dist + xa * side, c, fov))
    close('oh_dzus', 'OH_ICEFUEL_Panel', 'dzus', lambda h: -h[0].y)
    close('oh_phil', 'OH_CVR_Panel', 'phil', lambda h: h[0].x)
    close('oh_small', 'OH_PRESS_Panel', 'slot_s', lambda h: h[0].x, fov=7)
    close('oh_fire_slot', 'OH_FIRE_Panel', 'slot_s', lambda h: h[0].x, fov=7)
    close('ped_sel', 'CKPT_PED_SELECT', 'dzus', lambda h: -h[0].x, dist=0.14, side=0.06)
    close('ped_aft', 'CKPT_PED_TRIM', 'dzus', lambda h: h[0].x, dist=0.14)
    close('ped_trim_phil', 'CKPT_PED_TRIM', 'phil_s', lambda h: h[0].x, dist=0.12, fov=7)
    close('ped_audio', 'CKPT_PED_AUDIO_L', 'dzus', lambda h: h[0].x, dist=0.14)
    def center(oname):
        o = D.objects[oname]; return sum((o.matrix_world @ Vector(b) for b in o.bound_box), Vector()) / 8
    BASE.append(look('oh_ice_wide', EYE_C, center('OH_ICEFUEL_Panel'), 17))
    BASE.append(look('oh_cvr_wide', EYE_F, center('OH_CVR_Panel'), 13))
    BASE.append(look('oh_fire_wide', EYE_C, center('OH_FIRE_Panel'), 15))
    sel = center('CKPT_PED_SELECT'); BASE.append(look('ped_sel_wide', sel + Vector((0.12, 0.16, 0.20)), sel, 34))
    trim = center('CKPT_PED_TRIM'); BASE.append(look('ped_aft_wide', trim + Vector((0.14, 0.22, 0.32)), trim, 30))
    ar = D.objects['GS_FGP_YD_ArrowR']; a = ar.matrix_world.translation.copy()
    BASE.append(look('fgp_rh', a + Vector((0.06, 0.26, 0.10)), a + Vector((0.004, 0, 0)), 9))
    BASE.append(look('fgp_rh_side', a + Vector((-0.10, 0.12, 0.06)), a + Vector((0.006, 0, 0)), 9))
    json.dump(BASE, open(CJ, 'w'), indent=1)
CAMS = [dict(c, name='%s_%s' % (c['name'], TAG)) for c in BASE if ONLY is None or c['name'] in ONLY]
g = {'__name__': '__main__', 'CAMS': CAMS, 'OUT': OUT, 'MODES': ['mat'], 'HIDE': ['CAB_FCD_Door', 'CAB_PartitionFwd', 'CAB_PartitionFwdTrim', 'CAB_BulkheadEntranceL']}
exec(open(r"C:\dev\do328jet\blender\tools\ck\cr\rend_photocam_far.py", encoding='utf-8').read(), g)
print('V084N_REND_DONE', TAG, len(CAMS))
