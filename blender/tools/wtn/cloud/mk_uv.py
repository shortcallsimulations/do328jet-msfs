# collect the three layouts into one per-loop UV array (apply npz) + layout preview + test textures per set
import sys, pickle, json, numpy as np
sys.path.insert(0, '.')
from wtn_lib import Geo
from PIL import Image, ImageDraw, ImageFont
g = Geo('wtn_geo.npz'); O = pickle.load(open('t_all.pkl', 'rb'))
RES = {}
for s in ('WINGS', 'TAIL', 'NACELLES'): RES.update(pickle.load(open('layout_%s.pkl' % s, 'rb')))
UV = np.full((len(g.LV), 2), np.nan)
for s, (UVL, info) in RES.items():
    k = np.fromiter(UVL.keys(), np.int64); v = np.array(list(UVL.values())); UV[k] = v
# every loop of the three sets covered?
assert np.isfinite(UV).all(), int((~np.isfinite(UV[:, 0])).sum())
LP_OBJ = g.POBJ[g.LP]; LV_LOCAL = g.LV - g.OV[LP_OBJ]
np.savez_compressed('wtn_uv_r5.npz', NAMES=np.array(g.names), OL=g.OL, OP=g.OP, UV=UV.astype(np.float32), LV_LOCAL=LV_LOCAL,
                    MAIN_MD5=np.array('e7cf6c8cfd4fd5dc157e533f70be7abc'))
json.dump({s: info for s, (UVL, info) in RES.items()}, open('wtn_uv_r5_info.json', 'w'), indent=1, default=float)
# class per poly: template name / other-full / other-hidden
cls = {}
for k, o in O.items():
    for p in o['inplace']: cls[p] = k
N = 4096; F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 56)
COL = {'WING_UP_L': (90, 160, 255), 'WING_UP_R': (255, 150, 80), 'WING_LO_L': (60, 110, 200), 'WING_LO_R': (200, 110, 50),
       'FIN_L': (90, 160, 255), 'FIN_R': (255, 150, 80), 'HT_UP': (120, 220, 120), 'HT_LO': (70, 160, 70),
       'NAC_OUT_L': (90, 160, 255), 'NAC_IN_L': (60, 110, 200), 'NAC_OUT_R': (255, 150, 80), 'NAC_IN_R': (200, 110, 50),
       'PYL_OUT_L': (150, 200, 255), 'PYL_IN_L': (120, 170, 230), 'PYL_OUT_R': (255, 200, 150), 'PYL_IN_R': (230, 170, 120)}
for s, (UVL, info) in RES.items():
    d = info['density_px_per_m']
    objs = [i for i, m in enumerate(g.meta) if m['set'] == s]
    P = np.concatenate([np.arange(g.OP[i], g.OP[i + 1]) for i in objs])
    sel = np.isin(g.TP, P); TT = g.TL[sel]; TPs = g.TP[sel]
    U = UV[TT]
    lay = Image.new('RGB', (N, N), (255, 0, 255)); dr = ImageDraw.Draw(lay)
    # hidden vs full other: by scale - compare uv area / 3d area
    X = g.V[g.LV[TT]]; a3 = 0.5 * np.linalg.norm(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]), axis=1)
    f1 = U[:, 1] - U[:, 0]; f2 = U[:, 2] - U[:, 0]; a2 = 0.5 * np.abs(f1[:, 0] * f2[:, 1] - f1[:, 1] * f2[:, 0]) * N * N
    ratio = np.bincount(TPs - P.min(), a2, P.max() - P.min() + 1) / np.maximum(np.bincount(TPs - P.min(), a3, P.max() - P.min() + 1), 1e-12) / d / d
    for t in range(len(TT)):
        p = TPs[t]; c = cls.get(p)
        if c: col = COL[c]
        else:
            r = ratio[p - P.min()]; col = (235, 235, 235) if r > 0.25 else (110, 110, 110)
        dr.polygon([(U[t, j, 0] * N, (1 - U[t, j, 1]) * N) for j in range(3)], fill=col)
    a = np.asarray(lay).astype(np.float32)
    # 25 cm checker in template metres (px period = 0.25 m * d)
    yy, xx = np.mgrid[0:N, 0:N]; per = 0.25 * d; chk = ((xx // per + yy // per) % 2).astype(np.float32)
    a = a * (0.78 + 0.22 * chk[..., None])
    lay2 = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); dr2 = ImageDraw.Draw(lay2)
    for k in [k for k in O if O[k]['set'] == s]:
        L = O[k]['L']; uv = UV[L]; c = uv.mean(0)
        dr2.text((c[0] * N, (1 - c[1]) * N), k, fill=(0, 0, 0), font=F, anchor='mm')
    lay2.save('tex_%s_test.png' % s); lay2.resize((1024, 1024), Image.LANCZOS).save('/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/lay_%s.png' % s)
    print(s, 'density %.0f px/m, other scale %.3f' % (d, info['other_scale']))
