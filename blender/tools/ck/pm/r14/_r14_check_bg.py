# r14 checks in BACKGROUND on the new file: UHQ glass-top / A-post edge columns (r14/_r14_edges.py), per-column hit segments for the
# blue / p14 / dcp cameras (r14/_r14_segs.py), and the gap between the moved seal / lip and the glass.
#   blender -b <new.blend> --factory-startup --python _r14_check_bg.py -- <out.json>
import bpy, sys, json, traceback, os
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; R = {}
H = r'C:\dev\do328jet\blender\tools\ck\pm\r14'
try:
    bpy.context.scene.frame_set(0)
    g = {}; exec(open(os.path.join(H, '_r14_edges.py'), encoding='utf-8').read(), g); R['uhq'] = g['result']
    s = {}; exec(open(os.path.join(H, '_r14_segs.py'), encoding='utf-8').read(), s)
    CAMS = {"blue": [[-0.025226720361460887, 4.942953627241635, 2.8716812844449335, -3.1342668363042074, -0.20571274055303337, 0.000485854267214458, 908.850888792683, 42.04425696062472, 100.44428689891319, 0.0], 1206, 824, [100, 120, 140, 160, 180, 200, 220, 240, 260, 280, 300, 320, 340, 360, 380, 400, 420, 440, 460, 480, 500, 520, 540, 560, 640, 660, 680, 700, 720, 740, 760, 780, 800, 820, 840, 860, 880, 900, 920, 940, 960, 980, 1000, 1020, 1040, 1060, 1080, 1100], 0, 160], "p14": [[-0.03522889646785871, 4.4738215956602945, 3.0183835144555418, 3.139646528236335, -0.010027992042749546, 0.0022841993447635747, 1266.48651099199, 35.27377536968663, -120.06216053249938, 0.0], 1500, 1019, [0, 20, 40, 60, 80, 100, 120, 140, 160, 180, 200, 220, 240, 260, 280, 300, 320, 340, 360, 380, 400, 1080, 1100, 1120, 1140, 1160, 1180, 1200, 1220, 1240, 1260, 1280, 1300, 1320, 1340, 1360, 1380, 1400, 1420, 1440, 1460, 1480], 0, 260], "dcp": [[0.029949901947204875, 4.289926374280162, 3.07434446344987, 3.121991183308363, -0.2910613770107506, 0.010890778057488155, 1198.4536291840477, -62.20513362339768, 110.92916089153339, -0.0642], 2576, 1717, [60, 200, 400, 600, 800, 1000, 1150, 1400, 1600, 1800, 2000, 2200, 2400, 2520], 0, 900]}
    R['segs'] = {k: s['segs'](v[0], v[1], v[2], v[3], v[4], v[5], 1) for k, v in CAMS.items()}
    gl = bpy.data.objects['GLASS_Cockpit']; Mi = gl.matrix_world.inverted(); gap = {}
    for n in ('CKPT_WFWindshieldSeal_L', 'CKPT_WFWindshieldSeal_R', 'CKPT_WFWindshield_L', 'CKPT_WFWindshield_R'):
        o = bpy.data.objects[n]; ds = []
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            if not (0.15 < abs(w.x) < 0.65 and 3.15 < w.z < 3.30): continue
            ok, loc, nor, i = gl.closest_point_on_mesh(Mi @ w)
            if not ok: continue
            L = gl.matrix_world @ loc; d = (w - L).length
            if d < 0.006: ds.append(round(d * 1000, 2) * (1 if (w - L).dot(gl.matrix_world.to_3x3() @ nor) >= 0 else -1))
        gap[n] = {'n': len(ds), 'min_mm': min(ds) if ds else None, 'neg': sum(1 for x in ds if x < -0.05)}
    R['glass_gap'] = gap; R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-2000:]
json.dump(R, open(OUT, 'w')); print('R14_CHECK_DONE', R.get('ok'))
