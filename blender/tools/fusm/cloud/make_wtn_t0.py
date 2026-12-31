# WTN master: Replace-normal bitmap so that RNM(mesh normal, T) = the shipped (cloud-made) NORM on every texel.
import numpy as np, sys, json, hashlib, os
from PIL import Image
K, MESHN, SHIP, OUT = sys.argv[1:5]; N = 4096
M = np.asarray(Image.open(MESHN).convert('RGB')); S = np.asarray(Image.open(SHIP).convert('RGB'))
def dec(a): v = a.astype(np.float64) / 255.0 * 2 - 1; return v / np.linalg.norm(v, axis=1)[:, None]
def rnm(b, d):
    t = b + np.array([0, 0, 1.0]); u = d * np.array([-1, -1, 1.0]); r = t * (t * u).sum(1)[:, None] / t[:, 2:3] - u
    return r / np.linalg.norm(r, axis=1)[:, None]
def enc(v): return np.clip(np.round((v / np.linalg.norm(v, axis=1)[:, None] + 1) / 2 * 255), 0, 255).astype(np.uint8)
T = S.copy(); nf = np.abs(M.astype(np.int16) - [128, 128, 255]).max(-1) > 1
yy, xx = np.nonzero(nf); b = dec(M[yy, xx]); s = dec(S[yy, xx])
T[yy, xx] = enc(rnm(b * np.array([-1, -1, 1.0]), s))
chk = enc(rnm(b, dec(T[yy, xx]))); err = np.abs(chk.astype(int) - S[yy, xx].astype(int)).max(1)
Image.fromarray(T).save(OUT)
print(json.dumps({'K': K, 'mesh_nonflat': int(nf.sum()), 'roundtrip_le1': round(float((err <= 1).mean()), 5) if len(err) else 1.0, 'max': int(err.max()) if len(err) else 0,
                  'bytes': os.path.getsize(OUT), 'pixmd5': hashlib.md5(T.tobytes()).hexdigest()[:10]}))
