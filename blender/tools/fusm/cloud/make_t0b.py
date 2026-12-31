# T0b: where the new low-as-high mesh normal is not flat (outside the height zones), the Replace layer gets the RNM-inverse of the
# shipped normal, because Painter's mixed normal = RNM(mesh normal, normal channel) (fitted: 99.98 % within 2 levels).
import numpy as np, json, hashlib, zlib, os
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
N = 8192
M = np.asarray(Image.open('/mnt/user-data/uploads/do328jet_tex/export/_fusm_m1_meshN/FUSELAGE_m1_FUSELAGE_Normal.1001.png').convert('RGB'))
S = np.asarray(Image.open('/home/claude/do328/fus157/DO328_FUS_NORM_v157b.PNG').convert('RGB'))
T = np.array(Image.open('res_m1/FUSELAGE_T0_normal_base.png').convert('RGB'))
tid = np.fromfile('/tmp/claude-0/fusm_m1_tid.i32', np.int32).reshape(N, N); cov = tid >= 0
Hd = np.unpackbits(np.load('/tmp/claude-0/fusm_Hd4.npy'))[:N * N].reshape(N, N).astype(bool)
flatM = np.abs(M.astype(np.int16) - [128, 128, 255]).max(-1) <= 1
sel = cov & ~Hd & ~flatM
yy, xx = np.nonzero(sel)
def dec(a): return a.astype(np.float64) / 255.0 * 2 - 1
def rnm(b, d):
    t = b + np.array([0, 0, 1.0]); u = d * np.array([-1, -1, 1.0]); r = t * (t * u).sum(1)[:, None] / t[:, 2:3] - u
    return r / np.linalg.norm(r, axis=1)[:, None]
def enc(v): v = v / np.linalg.norm(v, axis=1)[:, None]; return np.clip(np.round((v + 1) / 2 * 255), 0, 255).astype(np.uint8)
b = dec(M[yy, xx]); b /= np.linalg.norm(b, axis=1)[:, None]; s = dec(S[yy, xx]); s /= np.linalg.norm(s, axis=1)[:, None]
binv = b * np.array([-1, -1, 1.0])
dT = rnm(binv, s)
chk = enc(rnm(b, dec(enc(dT))))
err = np.abs(chk.astype(int) - S[yy, xx].astype(int)).max(1)
T[yy, xx] = enc(dT)
Image.fromarray(T).save('res_m1/FUSELAGE_T0b_normal_base.png')
os.makedirs('/mnt/user-data/outputs/_stage_fusm_t0c', exist_ok=True)
for i in range(2):
    z = zlib.compress(np.ascontiguousarray(T[i * 4096:(i + 1) * 4096]).tobytes(), 6)
    open('/mnt/user-data/outputs/_stage_fusm_t0c/T0b_part%d.z' % i, 'wb').write(z)
r = {'texels_inverted': int(sel.sum()), 'roundtrip_le1': round(float((err <= 1).mean()), 5), 'roundtrip_max': int(err.max()), 'pixmd5': hashlib.md5(T.tobytes()).hexdigest()[:10]}
json.dump(r, open('t0b_info.json', 'w'), indent=1); print(r)
