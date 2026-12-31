# Flat-sheet sticker on the model RH ear: plane through the ear under the photo sticker (bottom 20 % = lip left out), top edge = the
# photo's top edge cast onto the ear and dropped into the plane, height from the median cast column length over the inboard 70 %.
import json, sys, numpy as np
exec(open('fit_plane_sticker.py').read().split('# ---- plane through')[0])
uu, vv = np.meshgrid(np.linspace(0.03, 0.97, 40), np.linspace(0.03, 0.80, 20))
quad = lambda u, v: ((1-u)*(1-v))[..., None]*TL+(u*(1-v))[..., None]*TR+(u*v)[..., None]*BR+((1-u)*v)[..., None]*BL
Ps = cast(quad(uu, vv).reshape(-1, 2)); Ps = Ps[~np.isnan(Ps).any(1)]
O = Ps.mean(0); _, sv, Vt = np.linalg.svd(Ps-O); n0 = Vt[2]
if n0 @ (Cc-O) < 0: n0 = -n0
pl = lambda P: np.c_[(P-O) @ e1, (P-O) @ e2]
cTL, cTR = cast(TL[None])[0], cast(TR[None])[0]
e1 = cTR-cTL; e1 -= (e1 @ n0)*n0; e1 /= np.linalg.norm(e1); e2 = np.cross(n0, e1)
if e2 @ (cast(BL[None])[0]-cTL) < 0: e2 = -e2
Wmm = float(np.linalg.norm(pl((cTR)[None])-pl(cTL[None])))*1000
cols = []
for u in np.linspace(0.0, 0.7, 15):
    top = TL+(TR-TL)*u; xb = BL[0]+(BR[0]-BL[0])*u; yb = np.interp(xb, BOT[:, 0], BOT[:, 1])
    seg = cast(np.linspace(top, [xb, yb], 60)); cols.append(np.linalg.norm(np.diff(pl(seg), axis=0), axis=1).sum()*1000)
Hmm = float(np.median(cols))
print('plane rms mm %.2f  W %.1f  H %.1f  (cols %s)' % (sv[2]/np.sqrt(len(Ps))*1000, Wmm, Hmm, np.round(cols, 0)))
# height field over the sticker rectangle (pressed along n0) and stretch
Pall = A.reshape(-1, 3); Pall = Pall[~np.isnan(Pall).any(1)]; ab = pl(Pall); hh = (Pall-O) @ n0
HF = LinearNDInterpolator(ab, hh); a0, b0 = pl(cTL[None])[0]
s_, d_ = np.meshgrid(np.linspace(0, Wmm, 29), np.linspace(0, Hmm, 19))
a = a0+s_/1000; b = b0+d_/1000; h = HF(np.c_[a.ravel(), b.ravel()]).reshape(a.shape)
P3 = O+a[..., None]*e1+b[..., None]*e2+h[..., None]*n0
su = np.linalg.norm(np.diff(P3, axis=1), axis=-1)/(Wmm/28/1000); sd = np.linalg.norm(np.diff(P3, axis=0), axis=-1)/(Hmm/18/1000)
np.set_printoptions(linewidth=200)
print('height above plane (mm), rows top->bottom, every 4th column:'); print(np.round(h[::3, ::4]*1000, 1))
print('vertical stretch %% (rows, every 4th col):'); print(np.round((sd[::3, ::4]-1)*100, 0))
pp = proj(P3.reshape(-1, 3)).reshape(19, 29, 2)
print('corners px', np.round(pp[0, 0]), np.round(pp[0, -1]), np.round(pp[-1, -1]), np.round(pp[-1, 0]), 'photo', TL, TR, BR, BL)
json.dump(dict(O=O.tolist(), n=n0.tolist(), e1=e1.tolist(), e2=e2.tolist(), TLw=cTL.tolist(), W=Wmm, H=Hmm), open('flat_sheet_R.json', 'w'), indent=1)
