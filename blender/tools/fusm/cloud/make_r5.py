# FUSELAGE master r5: where the shipped NORM still differs inside the height-layer zones (gear-door / hatch rings edited after Painter:
# gd_fill_r7, zf3, ext2), flatten the height layers locally (zone Z = those texels + 3 px) and let the Replace layer carry the shipped
# normal there (RNM-inverse where the mesh normal bends).
import numpy as np, json, hashlib, zlib, os
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
N = 8192
bad = np.unpackbits(np.load('/tmp/claude-0/fusm_inzone_bad.npy'))[:N * N].reshape(N, N).astype(bool)
Z = ndimage.binary_dilation(bad, iterations=3)
HF = {'skin_r5_joints': '/home/claude/do328/fus157/r4/ship/FUSELAGE_skin_r4_joints_h16.png', 'skin_r5_rivets': '/home/claude/do328/fus157/r4/ship/FUSELAGE_skin_r4_rivets_h16.png',
      'skin_r5_rivets_est': '/home/claude/do328/fus157/r4/ship/FUSELAGE_skin_r4_rivets_est_h16.png',
      'fair_r2_fasteners': '/mnt/user-data/uploads/do328jet_tex/resources/fair_r1/FUSELAGE_fairing_fasteners_h16.png', 'fair_r2_joints': '/mnt/user-data/uploads/do328jet_tex/resources/fair_r1/FUSELAGE_fairing_joints_h16.png'}
OUT = '/mnt/user-data/outputs/_stage_fusm_r5'; os.makedirs(OUT, exist_ok=True); rep = {'zone_texels': int(Z.sum())}
for k, f in HF.items():
    h = np.array(Image.open(f)).astype(np.uint16); n = int((Z & (np.abs(h.astype(np.int32) - 32767) > 8)).sum())
    h2 = h.copy(); h2[Z] = 32767
    rep[k] = {'texels_flattened': n, 'pixmd5': hashlib.md5(h2.byteswap().tobytes()).hexdigest()[:10]}
    open(OUT + '/%s.z' % k, 'wb').write(zlib.compress(h2.astype('>u2').tobytes(), 6))
# T0c
M = np.asarray(Image.open('/mnt/user-data/uploads/do328jet_tex/export/_fusm_m1_meshN/FUSELAGE_m1_FUSELAGE_Normal.1001.png').convert('RGB'))
S = np.asarray(Image.open('/home/claude/do328/fus157/DO328_FUS_NORM_v157b.PNG').convert('RGB'))
T = np.array(Image.open('res_m1/FUSELAGE_T0b_normal_base.png').convert('RGB'))
def dec(a): v = a.astype(np.float64) / 255.0 * 2 - 1; return v / np.linalg.norm(v, axis=1)[:, None]
def rnm(b, d):
    t = b + np.array([0, 0, 1.0]); u = d * np.array([-1, -1, 1.0]); r = t * (t * u).sum(1)[:, None] / t[:, 2:3] - u
    return r / np.linalg.norm(r, axis=1)[:, None]
def enc(v): return np.clip(np.round((v / np.linalg.norm(v, axis=1)[:, None] + 1) / 2 * 255), 0, 255).astype(np.uint8)
yy, xx = np.nonzero(Z); b = dec(M[yy, xx]); s = dec(S[yy, xx])
T[yy, xx] = enc(rnm(b * np.array([-1, -1, 1.0]), s))
for i in range(2): open(OUT + '/T0c_part%d.z' % i, 'wb').write(zlib.compress(np.ascontiguousarray(T[i * 4096:(i + 1) * 4096]).tobytes(), 6))
Image.fromarray(T).save('res_m1/FUSELAGE_T0c_normal_base.png')
rep['T0c_pixmd5'] = hashlib.md5(T.tobytes()).hexdigest()[:10]
np.save('/tmp/claude-0/fusm_Z.npy', np.packbits(Z))
json.dump(rep, open('r5_info.json', 'w'), indent=1); print(json.dumps(rep, indent=1))
