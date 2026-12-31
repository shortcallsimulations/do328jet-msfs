"""DO328JET ext2 canoe r2 option B (2026-10-29): after fix_canoe r1, shorten the moving (aft) part of the inboard flap-track fairing to
the photo.  Photo 'fairing flap track' (fitted camera, plane BL -1.64): moving part's aft bottom corner STA 11.095 / WL 3.453, aft top
11.256; ours ~11.24 / 11.434 (0.16-0.18 m long).  WING_FlapCanoeAft_In_L/R (children of WING_Flap_L/R): every vertex aft of the joint
(STA > 10.90) is pulled forward  s' = 10.90 + (s - 10.90) * k,  k = (11.256 - 10.90) / (11.434 - 10.90) = 0.667  - one scale puts both
the top (11.256) and the bottom corner (~11.13 vs photo 11.095) on the photo.  Heights / widths / UVs unchanged.  Frame 0 (flaps up).
Usage: blender -b <in.blend> --factory-startup --python fix_canoe_aft.py -- <check|save> [out.blend] <report.json>
"""
import bpy, sys, json, hashlib
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
sc = bpy.context.scene; sc.frame_set(0)
S0, S_OLD, S_NEW = 10.90, 11.434, 11.256
k = (S_NEW - S0) / (S_OLD - S0)
R = {'mode': MODE, 'k': round(k, 4), 'sides': {}}
for side in ('R', 'L'):
    o = bpy.data.objects['WING_FlapCanoeAft_In_' + side]; me = o.data; mw = o.matrix_world.copy(); iw = mw.inverted()
    W = [mw @ v.co for v in me.vertices]; ys = [p.y for p in W]
    moved = 0
    for v, p in zip(me.vertices, W):
        if p.y > S0 + 1e-4:
            q = Vector((p.x, S0 + (p.y - S0) * k, p.z)); moved += 1
            if MODE == 'save': v.co = iw @ q
    if MODE == 'save': me.update()
    W2 = [mw @ v.co for v in me.vertices]
    # bottom-corner estimate: aft-most vertex within 15 mm of the keel
    zk = min(p.z for p in W2); bc = max(p.y for p in W2 if p.z < zk + 0.015)
    R['sides'][side] = {'moved': moved, 'sta_before': [round(min(ys), 4), round(max(ys), 4)], 'sta_after': [round(min(p.y for p in W2), 4), round(max(p.y for p in W2), 4)],
                        'keel_wl': round(zk, 4), 'bottom_corner_sta_after': round(bc, 4), 'parent': o.parent.name if o.parent else ''}
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
