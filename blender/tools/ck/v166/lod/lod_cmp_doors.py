# DO328JET interior LODs v2 - door-open review renders: the exterior with the passenger / service / baggage doors and both Type III
# exits OPEN (pose_dump.py 'extopen'), plus LOD00 / the deployed LOD01-03 (out155) / the new LOD01-03 (out_v2), same cameras.
#   python3 lod_cmp_doors.py <scene dir> <old lod dir> <new lod dir> <out dir>
import json, os, sys
sys.path.insert(0, '/home/claude/do328/msfs/lod')
from gltf_io import Gltf
from dump_scene import mat_info, dump
from lodrun import View, g
S, OLD, NEW, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
sc = json.load(open(os.path.join(S, 'scene.json')))
def mats(d, n, tag):
    gl = Gltf(os.path.join(d, 'DO328JET_Interior_LOD%s.gltf' % n)); m = mat_info(gl)
    for x in m: x['skip'] = False
    dump(gl, m, tag, S); return m
M = {}
for n in ('01', '02', '03'):
    M['O' + n] = mats(OLD, n, 'O' + n); M['N' + n] = mats(NEW, n, 'N' + n)
# (BL + left, STA, WL); door centres main (1.20, 5.48, 2.55) LH, service (-1.20, 14.11, 2.50) RH, baggage (1.19, 15.80, 2.45) LH
CAMS = {'main_door_8m': dict(eye=g(8.5, 3.6, 2.9), at=g(0.6, 5.6, 2.6), fov=28),
        'main_door_25m': dict(eye=g(24.0, 1.0, 3.0), at=g(0.8, 6.5, 2.6), fov=22),
        'service_door_8m': dict(eye=g(-8.5, 15.6, 2.9), at=g(-0.6, 14.0, 2.6), fov=28),
        'baggage_door_8m': dict(eye=g(8.5, 17.5, 2.8), at=g(0.6, 15.8, 2.5), fov=28),
        'baggage_door_25m': dict(eye=g(24.0, 22.0, 3.0), at=g(0.8, 14.0, 2.6), fov=22)}
with View(S) as v:
    v.load('ext', 'extopen_pos.f32', 'extopen_mat.u16', sc['extopen_mats']); v.load('L00', 'int_pos.f32', 'int_mat.u16', sc['int_mats'])
    for k, m in M.items(): v.load(k, k + '_pos.f32', k + '_mat.u16', m)
    for cn, c in CAMS.items():
        for s in ('L00', 'O01', 'N01', 'O02', 'N02', 'O03', 'N03'):
            v.shot(dict(c, w=1200, h=800), ['ext', s], os.path.join(OUT, '%s_%s.png' % (cn, s)))
    print(v.errs[:5])
