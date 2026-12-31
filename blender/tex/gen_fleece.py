# DO328JET - procedural sheepskin (fleece) textures for the crew-seat covers (2026-10-09, crew seats v3).
# Original procedural work (numpy) - no borrowed material.  Writes into the folder given as argv[1]:
#   DO328_FLEECE_SHELL_ALBD.PNG  1024^2 RGBA, tiles 0.25 m (v2: locks 4-10 mm, tufted): RGB = fibre colour, A = lock (clump) height 0..1.  The shell layers of the
#                                cover are alpha-tested against rising cutoffs (msfs_export FLEECE), so a texel shows up to the layer
#                                whose cutoff is below its height - locks of curly wool with gaps between them.
#   DO328_FLEECE_FIN_ALBD.PNG    512 x 128 RGBA: side view of the pile for the fins on the silhouette edges (v = 0 root .. 1 tip).
#   DO328_FLEECE_BASE_ALBD.PNG   1024^2 RGB: matted root layer under the shells (darker, lock pattern).
#   DO328_FLEECE_BASE_NORM.PNG   1024^2 RGB tangent-space normal map of the root layer (DirectX convention: green = -dV).
# Colour: 'cream / off-white' (the author, 2026-10-09; UHQ + n255ds photos) - tips sRGB ~(226, 218, 202).
import numpy as np, sys, os
from PIL import Image
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
rng = np.random.default_rng(328)
N = 1024
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
H = np.zeros((N, N), np.float32); ID = np.zeros((N, N), np.int32)
# --- locks: ~0.24 mm/px; lock radius 2.2 - 5.1 mm (9 - 21 px), lobed outline, cone-ish height, random peak height
NL = 3300
cx = rng.uniform(0, N, NL); cy = rng.uniform(0, N, NL)
r0 = rng.uniform(9, 21, NL); hp = rng.uniform(0.55, 1.0, NL)
ph1 = rng.uniform(0, 2*np.pi, NL); ph2 = rng.uniform(0, 2*np.pi, NL); a1 = rng.uniform(0.08, 0.22, NL); a2 = rng.uniform(0.04, 0.14, NL)
k1 = rng.integers(2, 5, NL); k2 = rng.integers(4, 8, NL); cf = rng.uniform(0.9, 1.6, NL); cp = rng.uniform(0, 2*np.pi, NL)
for k in range(NL):
    R = int(r0[k]*1.5)+2
    x0 = int(cx[k])-R; y0 = int(cy[k])-R
    xs = (np.arange(x0, x0+2*R+1)) % N; ys = (np.arange(y0, y0+2*R+1)) % N
    dx = (np.arange(x0, x0+2*R+1)-cx[k])[None, :]; dy = (np.arange(y0, y0+2*R+1)-cy[k])[:, None]
    d = np.sqrt(dx*dx+dy*dy)+1e-6; th = np.arctan2(dy, dx)
    rr = r0[k]*(1+a1[k]*np.sin(k1[k]*th+ph1[k])+a2[k]*np.sin(k2[k]*th+ph2[k]))
    t = np.clip(1-(d/rr), 0, 1)
    h = hp[k]*(t**0.6)*(0.86+0.14*np.sin(cf[k]*d+2.0*th+cp[k]))      # curl: a spiral ridge in each lock
    sub = H[np.ix_(ys, xs)]
    m = h > sub
    sub2 = np.where(m, h, sub); H[np.ix_(ys, xs)] = sub2
    ids = ID[np.ix_(ys, xs)]; ID[np.ix_(ys, xs)] = np.where(m, k, ids)
# --- fibre streaks: fine anisotropic noise (strands ~ 1-2 px), stronger toward lock edges (frayed tips)
def tile_noise(scale, octaves=3, seed=1):
    r = np.random.default_rng(seed); out = np.zeros((N, N), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        n = int(N/scale)*(2**o); n = max(n, 4)
        g = r.standard_normal((n, n)).astype(np.float32)
        f = np.fft.rfft2(g); F = np.zeros((N, N//2+1), np.complex64)
        h_ = n//2; F[:h_, :h_+1] = f[:h_, :h_+1]; F[-h_:, :h_+1] = f[-h_:, :h_+1]
        out += amp*np.fft.irfft2(F, s=(N, N)).astype(np.float32); tot += amp; amp *= 0.5
    out /= tot; out = (out-out.mean())/(out.std()+1e-6); return out
nf = tile_noise(2.0, 2, 7)                     # fibre-scale
nm = tile_noise(24.0, 3, 9)                    # mottling
nl = tile_noise(110.0, 2, 13)                  # v2: tufts / waves over a few cm (sheepskin is not an even carpet)
H = H*np.clip(0.80+0.20*nl, 0.45, 1.15)
edge = np.clip(1-H/0.6, 0, 1)
A = np.clip(H*(1+0.18*nf*(0.4+edge)) + 0.03*nm, 0, 1)
A[H < 0.04] = 0.0
# --- colour: per-lock tint (slight warm / cool / brightness), fibre streaks, darker toward the root (lower heights)
tip = np.array([226, 218, 202], np.float32)/255.0
lb = rng.uniform(-0.07, 0.04, (NL, 1)).astype(np.float32); lw = rng.uniform(-0.015, 0.015, (NL, 1)).astype(np.float32)
lt = lb+lw*np.array([[1.0, 0.2, -1.0]], np.float32)          # brightness + a slight warm / cool shift per lock
C = tip[None, None, :]*(1+lt[ID])
C *= (0.80+0.20*np.clip(A, 0, 1))[..., None]
C *= (1+0.05*nf)[..., None]
C = np.clip(C, 0, 1)
img = np.dstack([C*255, A[..., None]*255]).astype(np.uint8)
Image.fromarray(img, 'RGBA').save(os.path.join(OUT, 'DO328_FLEECE_SHELL_ALBD.PNG'))
# --- base (root) layer: matted, darker, lock pattern visible
Hb = np.clip(H, 0, 1)
B = tip[None, None, :]*(0.50+0.30*Hb[..., None])*(1+0.04*nm[..., None])*(1+0.03*nf[..., None])
Image.fromarray((np.clip(B, 0, 1)*255).astype(np.uint8), 'RGB').save(os.path.join(OUT, 'DO328_FLEECE_BASE_ALBD.PNG'))
# normal map from a blurred height (wrap): DirectX convention (G = -dH/dv)
def blur(a, s):
    k = np.fft.rfftfreq(N)[None, :]**2+np.fft.fftfreq(N)[:, None]**2
    return np.fft.irfft2(np.fft.rfft2(a)*np.exp(-2*(np.pi**2)*(s**2)*k), s=(N, N)).astype(np.float32)
Hs = blur(Hb+0.15*nf*0.2, 1.5)*6.0
gx = (np.roll(Hs, -1, 1)-np.roll(Hs, 1, 1))*0.5; gy = (np.roll(Hs, -1, 0)-np.roll(Hs, 1, 0))*0.5
nx = -gx; ny = gy; nz = np.ones_like(gx)                 # image rows go down = -V: DirectX green = +dH/drow... (see header)
L = np.sqrt(nx*nx+ny*ny+nz*nz); nx /= L; ny /= L; nz /= L
Nimg = np.dstack([(nx*0.5+0.5), (ny*0.5+0.5), (nz*0.5+0.5)])
Image.fromarray((Nimg*255).astype(np.uint8), 'RGB').save(os.path.join(OUT, 'DO328_FLEECE_BASE_NORM.PNG'))
# --- fin texture: 512 (along the edge, tiles 0.20 m) x 128 (root at the bottom row .. tip at the top row)
FW, FH = 512, 128
fa = np.zeros((FH, FW), np.float32); fc = np.zeros((FH, FW, 3), np.float32)
vv = (FH-1-np.arange(FH))[:, None]/(FH-1)              # 0 at the root (bottom row) .. 1 at the tip (top row)
for k in range(140):
    c = rng.uniform(0, FW); w = rng.uniform(5, 14); top = rng.uniform(0.55, 1.0); lean = rng.uniform(-6, 6)
    xs = np.arange(FW)[None, :]
    for sh in (-FW, 0, FW):
        xc = c+sh+lean*vv
        prof = np.clip(1-np.abs(xs-xc)/(w*(1-0.55*vv/top)), 0, 1)
        m = (prof > 0.05) & (vv <= top*(0.85+0.15*prof))
        fa = np.maximum(fa, np.where(m, 1.0, 0.0))
fs = tile_noise(2.0, 1, 11)[:FH, :FW]
fa = np.where((vv > 0.35) & (fs < -0.9*(1-vv)), 0.0, fa)  # frayed strands toward the tips
fa[vv[:, 0] < 0.06, :] = 1.0                             # matted root band
fc[:] = tip[None, None, :]*(0.80+0.20*vv)[..., None]
img = np.dstack([fc*255, fa[..., None]*255]).astype(np.uint8)
Image.fromarray(img, 'RGBA').save(os.path.join(OUT, 'DO328_FLEECE_FIN_ALBD.PNG'))
cov = [(float((A > t).mean())) for t in np.linspace(0.15, 0.95, 10)]
print('shell coverage by cutoff', [round(c, 3) for c in cov])
