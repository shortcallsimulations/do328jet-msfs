# Memphis '98: fixed painted registration N328SC (2026-11-13; the author: "Memphis should use a fixed N328SC reg, the test one can be dynamic").
#   python3 mem_reg.py <in FUS ALBD (deployed Memphis, 8K)> <out png> <preview dir>
# 1 the r5 design's REG placeholder (dashed grape box + 'REG', STA 18.4-20.0 / WL 3.08-3.28, lv4_designs.reg_box) is removed: inside that
#   box (3D, both sides) the texels the placeholder touched (white / teal / pink -> grape blends, dilated 2 px) are rebuilt: white paint +
#   the teal / pink wave lines re-drawn from centre lines measured on the untouched texels (the r5 canvas does not match the deployed
#   bake's lines: IoU 0.3; inpainting left ragged line edges);
# 2 'N328SC' in D-DIN Bold, grape, letters 0.30 m, in the white above the wave lines: STA 16.75-18.25 (centre 17.5), WL 3.08-3.38, side
#   projection (STA, WL) like the r5 titles, reading nose -> tail on the LH side and tail -> nose on the RH side (from outside);
#   colour = grape x the base white paint's own shading (as memphis_bake: design colour x paint shading).
# Texel -> 3D from fus157/fus_tex_v157.npz (FUSELAGE UVs unchanged on the outer skin since v1.57).
import sys, os, json, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, '/home/claude/do328/livery4')
from texpos import region_raster
from scipy.interpolate import UnivariateSpline
Image.MAX_IMAGE_PIXELS = None
IN, OUT, PV, DEF = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]; os.makedirs(PV, exist_ok=True)
GRAPE, WHITE = np.array((70, 30, 122), np.float32), np.array((246, 247, 249), np.float32)
TEAL, PINK = np.array((0, 184, 176), np.float32), np.array((255, 46, 136), np.float32)
FONT = '/mnt/user-data/uploads/do328jet/fonts/D-DIN-Bold.otf'
REG = 'N328SC'; S0, S1, W0, W1 = 16.75, 18.25, 3.08, 3.38          # text box (m): letters fill W0..W1 (cap height)
BOX = (18.33, 20.07, 3.04, 3.32)                                    # placeholder box + margin (s0, s1, w0, w1)
def s2l(c): c = np.asarray(c, np.float32) / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)
def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()
R = {'in': IN, 'in_md5': md5(IN), 'reg': REG, 'text_box_m': [S0, S1, W0, W1]}
img = np.array(Image.open(IN).convert('RGB')); base0 = img.copy(); R['def'] = DEF; R['def_md5'] = md5(DEF)
dimg = np.array(Image.open(DEF).convert('RGB'))
dl = s2l(dimg[::8, ::8].reshape(-1, 3).astype(np.float32)); dm = dimg[::8, ::8].reshape(-1, 3).astype(np.float32)
lum = dm.mean(1); sat = (dm.max(1) - dm.min(1)) / np.maximum(dm.max(1), 1); REF = np.median(dl[(lum > 200) & (sat < 0.06)], axis=0)
R['shade_ref_lin'] = [round(float(x), 4) for x in REF]
# text raster in (s, w) space: cap height = W1 - W0, 2000 px per m
PPM = 2000; fnt = ImageFont.truetype(FONT, 1000)
bb = fnt.getbbox('H'); cap = bb[3] - bb[1]; size = int(round(1000 * (W1 - W0) * PPM / cap)); fnt = ImageFont.truetype(FONT, size)
tb = fnt.getbbox(REG); tw = tb[2] - tb[0]; th_cap = fnt.getbbox('H')[3] - fnt.getbbox('H')[1]
MG = int(0.05 * PPM)                                # 5 cm margin all round (overshoot of round glyphs, AA)
TW, TH = int(round((S1 - S0) * PPM)) + 2 * MG, int(round((W1 - W0) * PPM)) + 2 * MG
txt = Image.new('L', (TW, TH), 0); d = ImageDraw.Draw(txt)
if tw > TW - 2 * MG: raise SystemExit('text wider than the box: %.2f m' % (tw / PPM))
d.text(((TW - tw) / 2 - tb[0], MG - fnt.getbbox('H')[1]), REG, font=fnt, fill=255)
TA = np.asarray(txt, np.float32) / 255.0
R['text_width_m'] = round(tw / PPM, 3); R['cap_height_m'] = round(th_cap / PPM, 3)
def sample(u, v):                                   # bilinear, u, v in px of TA (0 outside)
    out = (u >= 0) & (u <= TW - 1.001) & (v >= 0) & (v <= TH - 1.001)
    u = np.clip(u, 0, TW - 1.001); v = np.clip(v, 0, TH - 1.001); u0 = np.floor(u).astype(int); v0 = np.floor(v).astype(int); fu = u - u0; fv = v - v0
    return (TA[v0, u0] * (1 - fu) * (1 - fv) + TA[v0, u0 + 1] * fu * (1 - fv) + TA[v0 + 1, u0] * (1 - fu) * fv + TA[v0 + 1, u0 + 1] * fu * fv) * out
R['sides'] = {}
for side, sx in (('L', 1), ('R', -1)):
    X, (r0, c0), nt = region_raster(side, (16.3, 20.2), (2.65, 3.6)); H, W = X.shape[:2]
    ok = np.isfinite(X[..., 0]); Y = np.where(ok, X[..., 1], -9); Z = np.where(ok, X[..., 2], -9)
    C = img[r0:r0 + H, c0:c0 + W].astype(np.float32)
    # 1 placeholder removal: texels inside the box whose colour is a white -> grape blend (t = projection on grape - white, small residual)
    inbox = ok & (Y >= BOX[0]) & (Y <= BOX[1]) & (Z >= BOX[2]) & (Z <= BOX[3])
    dv = GRAPE - WHITE; t = ((C - WHITE) @ dv) / float(dv @ dv); res = np.linalg.norm(C - (WHITE + t[..., None] * dv), axis=-1)
    gr = inbox & (t > 0.06) & (res < 28)
    for other in (TEAL, PINK):                                                                   # grape blended with the teal / pink lines
        dv2 = GRAPE - other; t2 = ((C - other) @ dv2) / float(dv2 @ dv2); r2 = np.linalg.norm(C - (other + t2[..., None] * dv2), axis=-1)
        gr |= inbox & (t2 > 0.10) & (t2 < 0.95) & (r2 < 22)
    gr = ndimage.binary_dilation(gr, iterations=2) & inbox
    # rebuild those texels: the teal and pink wave lines are re-drawn from their own centre lines, measured on the untouched texels of
    # this side (median WL per 1 cm of STA, smoothing spline across the gaps), with their measured half-widths, over white paint; colours =
    # design colour x the default map's paint shading (memphis_bake).  Checked on the untouched texels of the box (report: recon_err).
    Dl = s2l(dimg[r0:r0 + H, c0:c0 + W]); shade = np.clip(Dl / REF, 0.45, 1.06).mean(-1, keepdims=True)
    px_m = 1.0 / 526.0
    near = ok & (Y > BOX[0] - 0.6) & (Y < BOX[1] + 0.4) & (Z > 2.55) & (Z < 3.35) & ~gr
    rec = np.zeros_like(C); lin_rec = s2l(WHITE)[None, None] * shade
    for nm, col in (('pink', PINK), ('teal', TEAL)):
        isc = near & (np.linalg.norm(C - col, axis=-1) < 45)
        ys, zs = Y[isc], Z[isc]; bins = np.round(ys / 0.01).astype(int); ub = np.unique(bins)
        sc_ = np.array([ys[bins == k].mean() for k in ub]); zc = np.array([np.median(zs[bins == k]) for k in ub])
        top = np.array([zs[bins == k].max() for k in ub]); bot = np.array([zs[bins == k].min() for k in ub])
        o_ = np.argsort(sc_); sc_, zc, top, bot = sc_[o_], zc[o_], top[o_], bot[o_]
        sp0 = UnivariateSpline(sc_, zc, s=len(sc_) * 0.0015 ** 2); sl = sp0.derivative()(sc_)
        wp = (top - bot) / np.sqrt(1 + sl ** 2); wmed = float(np.median(wp))
        good = np.abs(wp - wmed) < 0.12 * wmed            # bins whose line is whole (not cut by the placeholder mask / region edge)
        sp = UnivariateSpline(sc_[good], 0.5 * (top + bot)[good], s=int(good.sum()) * 0.0006 ** 2)
        dsp = sp.derivative()
        hw = wmed / 2 + 0.5 * px_m
        R.setdefault('lines', {}).setdefault(side, {})[nm] = {'bins': int(len(ub)), 'bins_used': int(good.sum()), 'half_width_m': round(hw, 4), 's_range': [round(float(sc_.min()), 2), round(float(sc_.max()), 2)]}
        dist = np.abs(Z - sp(Y)) / np.sqrt(1 + dsp(Y) ** 2)
        al = np.clip((hw - dist) / px_m + 0.5, 0, 1)[..., None] * (ok & (Y > sc_.min()) & (Y < sc_.max()))[..., None]
        lin_rec = lin_rec * (1 - al) + (s2l(col)[None, None] * shade) * al
    rec = l2s(lin_rec) * 255.0
    chk = inbox & ~ndimage.binary_dilation(gr, iterations=3)
    err = np.abs(rec[chk] - C[chk]).max(-1)
    lnk = chk & ((np.linalg.norm(C - WHITE, axis=-1) > 40))           # untouched line / line-edge texels in the box
    el = np.abs(rec[lnk] - C[lnk]).max(-1)
    R.setdefault('recon_err', {})[side] = {'n': int(chk.sum()), 'p50': round(float(np.percentile(err, 50)), 1), 'p95': round(float(np.percentile(err, 95)), 1), 'p99': round(float(np.percentile(err, 99)), 1),
                                           'line_n': int(lnk.sum()), 'line_p50': round(float(np.percentile(el, 50)), 1), 'line_p90': round(float(np.percentile(el, 90)), 1)}
    # the whole box is replaced (feathered over 4 px at its 3D edge), so the rebuilt lines have no seams against untouched texels
    dbox = ndimage.distance_transform_edt(inbox); fb = np.clip(dbox / 4.0, 0, 1)[..., None] * inbox[..., None]
    fb = np.maximum(fb, gr[..., None].astype(np.float32))
    C2 = C * (1 - fb) + rec * fb; gr = inbox
    # 2 lettering
    u = ((Y - S0) if sx > 0 else (S1 - Y)) * PPM + MG; v = (W1 - Z) * PPM + MG
    inside = ok & (Y > S0 - 0.05) & (Y < S1 + 0.05) & (Z > W0 - 0.05) & (Z < W1 + 0.05)
    a = np.zeros((H, W), np.float32); a[inside] = sample(u[inside], v[inside])
    letter = l2s(s2l(GRAPE)[None, None] * shade) * 255.0                           # grape x the default map's paint shading
    out = C2 * (1 - a[..., None]) + letter * a[..., None]
    # only texels that belong to this side's region may change
    chg = ok & ((gr) | (a > 0))
    blk = img[r0:r0 + H, c0:c0 + W]; blk[chg] = np.clip(np.round(out[chg]), 0, 255).astype(np.uint8)
    R['sides'][side] = {'tris': nt, 'block': [r0, c0, H, W], 'placeholder_texels': int(gr.sum()), 'letter_texels': int((a > 0.5).sum()),
                        'white_left_in_box_after': None}
    # previews (before / after)
    pad = 20; rr = np.nonzero(chg.any(1))[0]; cc = np.nonzero(chg.any(0))[0]
    y0_, y1_, x0_, x1_ = max(0, rr.min() - pad), rr.max() + pad, max(0, cc.min() - pad), cc.max() + pad
    bef = base0[r0 + y0_:r0 + y1_, c0 + x0_:c0 + x1_]; aft = img[r0 + y0_:r0 + y1_, c0 + x0_:c0 + x1_]
    Image.fromarray(np.concatenate([bef, np.full((8, bef.shape[1], 3), 255, np.uint8), aft], 0)).save(os.path.join(PV, 'mem_reg_%s.png' % side))
diff = np.any(img != base0, -1); R['changed_texels'] = int(diff.sum())
rr, cc = np.nonzero(diff); R['changed_bbox'] = [int(rr.min()), int(cc.min()), int(rr.max()), int(cc.max())]
Image.fromarray(img).save(OUT, optimize=False); R['out_md5'] = md5(OUT)
json.dump(R, open(os.path.join(PV, 'mem_reg_report.json'), 'w'), indent=1)
print(json.dumps({k: v for k, v in R.items() if k != 'sides'}), R['sides'])
