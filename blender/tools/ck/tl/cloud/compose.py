# DO328JET test livery ("TEST GRID", diagnostic only) - step 3: compose ALBD + COMP for one texture set.
#   python3 compose.py <FUS|TAIL|NAC|WNG> <out dir>
# Inputs: set_<K>.npz (dump_sets.py: exported glTF triangles, Blender axes BL +left / STA aft / WL up), /tmp/claude-0/tl_<K>_* maps
# (rast.c: per-texel world position / normal / triangle / overlap), the deployed COMP (_xfer/tl).
# Albedo: UV checker (128 px cells, column letter + row number in each cell, drawn in texture space), world grid lines (STA red,
# WL blue on side-facing surfaces, BL green on up / down-facing surfaces; thick = whole metre, constant pixel width), coordinate tags at
# the lattice points (world-space decals, upright for a viewer outside: S = station, W = waterline, L / R = buttock line), dark UV-island
# borders, magenta hatch where two different places share texels.  TAIL: calibration panel (albedo ramp, colours, roughness at metallic
# 0 / 1 in the COMP) + legend on both fin sides; FUS: legend on both aft sides.  COMP = deployed COMP except the panel.
import sys, os, json, math, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from scipy.spatial import cKDTree

K = sys.argv[1]; OUTD = sys.argv[2]; N = 4096; os.makedirs(OUTD, exist_ok=True)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'; CAP = 0.73
CF = {
    'FUS': dict(h=0.10, lines=dict(STA=(0.5, 1.0), WL=(0.25, 1.0), BL=(0.25, 1.0)), lat=dict(STA=1.0, WL=0.5, BL=0.5)),
    'NAC': dict(h=0.04, lines=dict(STA=(0.25, 1.0), WL=(0.25, 1.0), BL=(0.25, 1.0)), lat=dict(STA=0.5, WL=0.25, BL=0.25)),
    'TAIL': dict(h=0.06, lines=dict(STA=(0.25, 1.0), WL=(0.25, 1.0), BL=(0.25, 1.0)), lat=dict(STA=0.5, WL=0.5, BL=0.5)),
    'WNG': dict(h=0.07, lines=dict(STA=(0.5, 1.0), WL=(0.25, 1.0), BL=(0.25, 1.0)), lat=dict(STA=0.5, WL=0.5, BL=1.0)),
}[K]
T0 = time.time()
def log(*a): print('[%6.1f s]' % (time.time() - T0), *a, flush=True)

# ------------------------------------------------------------------ inputs
pos = np.fromfile('/tmp/claude-0/tl_%s_pos.f32' % K, np.float32).reshape(-1, 3)
nrm = np.fromfile('/tmp/claude-0/tl_%s_nrm.f32' % K, np.float32).reshape(-1, 3)
nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-6)
tid = np.fromfile('/tmp/claude-0/tl_%s_tid.i32' % K, np.int32); cfl = np.fromfile('/tmp/claude-0/tl_%s_cfl.u8' % K, np.uint8)
cov = tid >= 0
D = np.load('set_%s.npz' % K); UV = D['UV'].astype(np.float64) * N; P = D['P'].astype(np.float64)
e = UV[:, 1:] - UV[:, :1]; E = P[:, 1:] - P[:, :1]                      # (m, 2, 2) pixel edges, (m, 2, 3) world edges
det = e[:, 0, 0] * e[:, 1, 1] - e[:, 0, 1] * e[:, 1, 0]; ok = np.abs(det) > 1e-9
inv = np.zeros_like(e); inv[ok, 0, 0] = e[ok, 1, 1] / det[ok]; inv[ok, 1, 1] = e[ok, 0, 0] / det[ok]
inv[ok, 0, 1] = -e[ok, 0, 1] / det[ok]; inv[ok, 1, 0] = -e[ok, 1, 0] / det[ok]
Jt = np.einsum('mij,mjk->mik', inv, E).astype(np.float32)               # (m, 2, 3): world displacement per +1 px in x / y
sv = np.linalg.svd(Jt.astype(np.float64), compute_uv=False)              # (m, 2): metres per px, coarse / fine direction
log('inputs', K, 'texels', int(cov.sum()))

# ------------------------------------------------------------------ base: checker + cell ids (texture space)
CELL = 128
yy, xx = np.divmod(np.arange(N * N, dtype=np.int64), N)
chk = ((xx // CELL + yy // CELL) % 2).astype(np.float32)
col = np.empty((N * N, 3), np.float32); col[:] = (0.80 - 0.10 * chk)[:, None]
def colname(i): return chr(65 + i) if i < 26 else 'A' + chr(65 + i - 26)
idm = Image.new('L', (N, N), 0); dr = ImageDraw.Draw(idm); fid = ImageFont.truetype(FONT, 18)
for cy in range(N // CELL):
    for cx in range(N // CELL):
        dr.text((cx * CELL + 5, cy * CELL + 4), '%s%d' % (colname(cx), cy + 1), font=fid, fill=255)
ida = np.asarray(idm, np.float32).reshape(-1) / 255.0 * 0.85; del idm
col = col * (1 - ida[:, None]) + 0.30 * ida[:, None]
del chk, ida

# ------------------------------------------------------------------ world grid lines
AX = {'BL': 0, 'STA': 1, 'WL': 2}
RGB = {'STA': (0.80, 0.08, 0.08), 'WL': (0.10, 0.25, 0.85), 'BL': (0.05, 0.55, 0.15)}
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
CH = 1 << 21
for c0 in range(0, N * N, CH):
    sl = slice(c0, c0 + CH); m = cov[sl]; t = np.where(m, tid[sl], 0); J = Jt[t]
    anw = np.abs(nrm[sl, 2])
    W = {'STA': np.ones(len(t), np.float32), 'WL': 1 - smooth(0.45, 0.65, anw), 'BL': smooth(0.55, 0.75, anw)}
    for f in ('BL', 'WL', 'STA'):
        a = AX[f]; v = pos[sl, a].astype(np.float64); g = np.hypot(J[:, 0, a], J[:, 1, a]).astype(np.float64) + 1e-9
        s, S = CF['lines'][f]
        dmin = np.abs(v - s * np.round(v / s)) / g; dmaj = np.abs(v - S * np.round(v / S)) / g
        wmaj = np.where((f == 'BL') & (np.abs(v) < 0.5 * s), 1.8, 1.1)          # centreline extra thick
        amin = np.clip(0.6 + 0.5 - dmin, 0, 1) * np.clip((s / g - 5) / 5, 0, 1) * 0.8
        amaj = np.clip(wmaj + 0.5 - dmaj, 0, 1) * np.clip((S / g - 5) / 5, 0, 1)
        al = (np.maximum(amin, amaj) * W[f] * m).astype(np.float32)
        col[sl] = col[sl] * (1 - al[:, None]) + np.array(RGB[f], np.float32)[None, :] * al[:, None]
log('lines')

# ------------------------------------------------------------------ island borders + overlap hatch
cv2 = cov.reshape(N, N)
inner = cv2.copy(); inner[1:, :] &= cv2[:-1, :]; inner[:-1, :] &= cv2[1:, :]; inner[:, 1:] &= cv2[:, :-1]; inner[:, :-1] &= cv2[:, 1:]
border = (cv2 & ~inner).reshape(-1)
col[border] = col[border] * 0.35
hat = (cfl > 0) & (((xx + yy) // 6) % 2 == 0)
col[hat] = (1.0, 0.0, 1.0)
del inner, xx, yy
log('borders', int(border.sum()), 'overlap texels', int((cfl > 0).sum()))

# ------------------------------------------------------------------ decals (world space)
ci = np.nonzero(cov & (cfl == 0))[0]
tree = cKDTree(pos[ci].astype(np.float64))
dcol = np.zeros((N * N, 3), np.float32); dal = np.zeros(N * N, np.float32)            # albedo decal layer (premultiplied)
ccol = np.zeros((N * N, 3), np.float32); cal = np.zeros(N * N, np.float32)            # COMP decal layer
log('tree', len(ci))

def frame(n0, cls):
    up = np.array([0.0, 0.0, 1.0]) if cls in 'LR' else np.array([0.0, -1.0, 0.0])
    up = up - up.dot(n0) * n0; up /= np.linalg.norm(up); right = np.cross(up, n0); return right, up

def density(k):
    s = sv[tid[k]]; return 1.0 / max(s[0], 1e-6), 1.0 / max(s[1], 1e-6)              # px per metre: coarse, fine

def place(p0, n0, right, up, img, G, ox, oy, comp=None, min_frac=0.0, avoid=True, ksrc=None, ptol=None):
    """img: (H, W, 4) premultiplied RGBA float, G px / m, (ox, oy) = image px of p0 (y down). Returns (placed, n texels)."""
    H, Wd = img.shape[:2]
    cx = (Wd / 2 - ox) / G; cy = (oy - H / 2) / G; ctr = p0 + right * cx + up * cy
    rad = 0.5 * math.hypot(Wd, H) / G + 0.02
    ii = ci[np.asarray(tree.query_ball_point(ctr, rad), dtype=np.int64)]
    if len(ii) == 0: return False, 0
    d = pos[ii].astype(np.float64) - p0
    keep = (nrm[ii] @ n0 > 0.8) & (np.abs(d @ n0) < (ptol if ptol is not None else 0.03 + 0.10 * rad))
    ii, d = ii[keep], d[keep]
    gx = ox + (d @ right) * G; gy = oy - (d @ up) * G
    inb = (gx >= 0) & (gx <= Wd - 1) & (gy >= 0) & (gy <= H - 1)
    ii, gx, gy = ii[inb], gx[inb], gy[inb]
    kref = ksrc if ksrc is not None else (ii[0] if len(ii) else None)
    if kref is None: return False, 0
    tc, tf = density(kref)
    if min_frac:
        exp = (Wd / G) * (H / G) * tc * tf
        if len(ii) < min_frac * exp: return False, len(ii)
    if avoid and len(ii) and (dal[ii] > 0.05).mean() > 0.002: return False, -1
    ratio = G / tc; sig = 0.45 * ratio if ratio > 1 else 0
    def samp(im):
        out = np.empty((len(ii), im.shape[2]), np.float32)
        for c in range(im.shape[2]):
            ch = ndimage.gaussian_filter(im[..., c], sig) if sig else im[..., c]
            out[:, c] = ndimage.map_coordinates(ch, [gy, gx], order=1, mode='constant')
        return out
    s = samp(img); a = np.clip(s[:, 3], 0, 1)
    dcol[ii] = s[:, :3] + (1 - a[:, None]) * dcol[ii]; dal[ii] = a + (1 - a) * dal[ii]
    if comp is not None:
        s2 = samp(comp); a2 = np.clip(s2[:, 3], 0, 1)
        ccol[ii] = s2[:, :3] + (1 - a2[:, None]) * ccol[ii]; cal[ii] = a2 + (1 - a2) * cal[ii]
    return True, len(ii)

def masks_to_premul(layers, H, Wd):
    """layers: list of (L mask uint8 image, rgb tuple, opacity) bottom -> top"""
    colp = np.zeros((H, Wd, 3), np.float32); a = np.zeros((H, Wd), np.float32)
    for mk, rgb, op in layers:
        m = np.asarray(mk, np.float32) / 255.0 * op
        colp = np.array(rgb, np.float32)[None, None, :] * m[..., None] + (1 - m[..., None]) * colp; a = m + (1 - m) * a
    return np.concatenate([colp, a[..., None]], -1)

def tag_img(text, h, G):
    capx = h * G; F = max(8, int(round(capx / CAP))); font = ImageFont.truetype(FONT, F)
    x0, _, x1, _ = font.getbbox(text)
    pad = 0.28 * capx; dot = 0.13 * capx; off = 0.20 * capx; a = dot + 2
    bw = (x1 - x0) + 2 * pad; bh = capx + 2 * pad
    Wd = int(math.ceil(a + off + bw + 2)); H = int(math.ceil(a + off + bh + 2))
    mb, mt, md = (Image.new('L', (Wd, H), 0) for _ in range(3))
    by1 = H - a - off; bx0 = a + off
    ImageDraw.Draw(mb).rectangle([bx0, by1 - bh, bx0 + bw, by1], fill=255)
    ImageDraw.Draw(mt).text((bx0 + pad - x0, by1 - pad), text, font=font, fill=255, anchor='ls')
    ImageDraw.Draw(md).ellipse([a - dot, H - a - dot, a + dot, H - a + dot], fill=255)
    return masks_to_premul([(mb, (1, 1, 1), 0.88), (mt, (0, 0, 0), 1.0), (md, (0, 0, 0), 1.0)], H, Wd), a, H - a

def fs(v):
    s = ('%.2f' % v).rstrip('0').rstrip('.'); return '0' if s in ('-0', '') else s

CLS = {'L': (0, 1.0), 'R': (0, -1.0), 'T': (2, 1.0), 'B': (2, -1.0)}       # normal axis, sign
def anchors(cls, a2, b2, third, la, lb, tol=0.012):
    """surface points with the class normal at lattice (a2 = la, b2 = lb); one per distinct surface (clustered on `third`)."""
    ax, sg = CLS[cls]
    sel = ci[(nrm[ci, ax] * sg) > 0.6]
    if len(sel) == 0: return []
    pts = pos[sel][:, [a2, b2]].astype(np.float64); tr = cKDTree(pts); out = []
    A, B = np.meshgrid(la, lb, indexing='ij'); Q = np.stack([A.ravel(), B.ravel()], -1)
    hits = tr.query_ball_point(Q, tol)
    for q, hh in zip(Q, hits):
        if not hh: continue
        hh = np.asarray(hh); k = sel[hh]; th = pos[k, third]; o = np.argsort(th); k, th = k[o], th[o]
        cuts = np.nonzero(np.diff(th) > 0.15)[0] + 1; cl = []
        for grp in np.split(np.arange(len(k)), cuts):
            kk = k[grp]; dd = np.hypot(pos[kk, a2] - q[0], pos[kk, b2] - q[1]); cl.append(kk[np.argmin(dd)])
        # surfaces closer than 0.3 m along the normal axis: keep the outermost (skin over a cove / well wall / rudder nose)
        cl.sort(key=lambda kk: -sg * pos[kk, third]); kept = []
        for kk in cl:
            if all(abs(pos[kk, third] - pos[j, third]) > 0.3 for j in kept): kept.append(kk)
        out += [(q, kk) for kk in kept]
    return out

def rng(a, step):
    v = pos[ci, a]; lo = math.floor(v.min() / step) * step; hi = math.ceil(v.max() / step) * step
    return np.round(np.arange(lo, hi + 1e-6, step), 3)

# ---------------- special decals first (they reserve their area)
def text_block(lines, h, G, title_rows=0):
    capx = h * G; F = max(8, int(round(capx / CAP))); font = ImageFont.truetype(FONT, F)
    lh = 1.55 * capx; pad = 0.6 * capx
    wmax = max(font.getbbox(l)[2] for l in lines)
    Wd = int(math.ceil(wmax + 2 * pad)); H = int(math.ceil(len(lines) * lh + 2 * pad - 0.4 * capx))
    mb, mt = Image.new('L', (Wd, H), 0), Image.new('L', (Wd, H), 0)
    ImageDraw.Draw(mb).rectangle([0, 0, Wd - 1, H - 1], fill=255)
    dt = ImageDraw.Draw(mt)
    for i, l in enumerate(lines): dt.text((pad, pad + capx + i * lh), l, font=font, fill=255, anchor='ls')
    return masks_to_premul([(mb, (1, 1, 1), 0.92), (mt, (0, 0, 0), 1.0)], H, Wd)

LEGEND = ['TEST GRID - diagnostic livery, not for release',
          'S = station  W = waterline  L / R = buttock line (m)',
          'red STA  blue WL  green BL  thick = whole metre',
          'checker 128 px, cell ID = texture column + row',
          'magenta hatch = UV overlap',
          'E1 / E2 = engine 1 (left) / engine 2 (right)']

def calib_panel(G):
    # metres
    patch, gap, lab, rowt, mar, title = 0.09, 0.01, 0.026, 0.24, 0.03, 0.035
    rows = [('ALBEDO sRGB', [((v, v, v), str(v)) for v in (0, 32, 64, 96, 118, 160, 192, 224, 255)], None),
            ('COLOUR', [((255, 0, 0), 'R'), ((0, 255, 0), 'G'), ((0, 0, 255), 'B'), ((0, 255, 255), 'C'), ((255, 0, 255), 'M'),
                        ((255, 255, 0), 'Y'), ((255, 128, 0), 'ORG'), ((24, 58, 110), 'NAVY'), ((243, 243, 243), 'WHITE')], None),
            ('ROUGH %  M0', [((128, 128, 128), str(int(round(r * 100)))) for r in np.linspace(0, 1, 9)], 0.0),
            ('ROUGH %  M1', [((235, 235, 235), str(int(round(r * 100)))) for r in np.linspace(0, 1, 9)], 1.0)]
    rh = patch + lab + 0.016
    Wm = mar * 2 + rowt + 9 * (patch + gap) - gap; Hm = mar * 2 + title * 1.6 + len(rows) * rh
    Wd, H = int(math.ceil(Wm * G)), int(math.ceil(Hm * G))
    alb = Image.new('RGB', (Wd, H), (242, 242, 242)); cmp_ = Image.new('RGB', (Wd, H), (255, 128, 0))  # AO 1, rough 0.5, metal 0
    da, dc = ImageDraw.Draw(alb), ImageDraw.Draw(cmp_)
    def px(m): return int(round(m * G))
    ft = ImageFont.truetype(FONT, max(8, int(round(title * G / CAP)))); fl = ImageFont.truetype(FONT, max(8, int(round(lab * 0.75 * G / CAP))))
    fr = ImageFont.truetype(FONT, max(8, int(round(lab * 0.8 * G / CAP))))
    da.rectangle([0, 0, Wd - 1, H - 1], outline=(0, 0, 0), width=max(2, px(0.006)))
    da.text((px(mar), px(mar + title)), 'CALIBRATION  albedo / colour / roughness', font=ft, fill=(0, 0, 0), anchor='ls')
    for r, (name, cells, metal) in enumerate(rows):
        y0 = mar + title * 1.6 + r * rh
        da.text((px(mar), px(y0 + patch * 0.6)), name, font=fr, fill=(0, 0, 0), anchor='ls')
        for c, (rgb, txt) in enumerate(cells):
            x0 = mar + rowt + c * (patch + gap)
            box = [px(x0), px(y0), px(x0 + patch) - 1, px(y0 + patch) - 1]
            da.rectangle(box, fill=tuple(int(v) for v in rgb))
            if metal is not None:
                rough = int(round(np.linspace(0, 1, 9)[c] * 255)); dc.rectangle(box, fill=(255, rough, int(metal * 255)))
            da.text((px(x0 + patch / 2), px(y0 + patch + lab * 0.85)), txt, font=fl, fill=(0, 0, 0), anchor='ms')
    a = np.ones((H, Wd, 1), np.float32)
    A = np.concatenate([np.asarray(alb, np.float32) / 255.0, a], -1); C = np.concatenate([np.asarray(cmp_, np.float32) / 255.0, a], -1)
    return A, C

placed_special = []
def special(cls, sta, wl_or_bl, img, G, comp=None):
    ax2 = 2 if cls in 'LR' else 0; third = 0 if cls in 'LR' else 2
    an = anchors(cls, 1, ax2, third, [sta], [wl_or_bl], tol=0.02)
    if cls in 'LR': an = [x for x in an if abs(pos[x[1], 0]) < 1.6 or K != 'FUS']
    an = sorted(an, key=lambda x: -abs(pos[x[1], 0]))[:1] if cls in 'LR' else an[:1]
    for q, k in an:
        n0 = nrm[k].astype(np.float64); r, u = frame(n0, cls); H, Wd = img.shape[:2]
        ok_, n = place(pos[k].astype(np.float64), n0, r, u, img, G, Wd / 2, H / 2, comp=comp, avoid=False, ksrc=k)
        placed_special.append((cls, sta, wl_or_bl, ok_, n))

if K == 'TAIL':
    G = 900.0; A, C = calib_panel(G); Lg = text_block(LEGEND, 0.035, G)
    for cls in 'LR':
        special(cls, 19.70, 4.70, A, G, comp=C)
        special(cls, 20.15, 5.31, Lg, G)
if K == 'FUS':
    G = 400.0; Lg = text_block(LEGEND, 0.07, G)
    for cls in 'LR': special(cls, 18.05, 2.95, Lg, G)
log('special', placed_special)

# ---------------- coordinate tags on the lattice
h = CF['h']; L = CF['lat']; nt = {'ok': 0, 'small': 0, 'cut': 0, 'overlap': 0}
for cls in 'LRTB':
    if cls in 'LR':
        la, lb, a2, b2, third = rng(1, L['STA']), rng(2, L['WL']), 1, 2, 0
    else:
        la, lb, a2, b2, third = rng(1, L['STA']), rng(0, L['BL']), 1, 0, 2
    for q, k in anchors(cls, a2, b2, third, la, lb):
        tc, tf = density(k)
        if h * tc < 9: nt['small'] += 1; continue
        if cls in 'LR': txt = 'S%s W%s' % (fs(q[0]), fs(q[1])) + ((' E1' if pos[k, 0] > 0 else ' E2') if K == 'NAC' else '')
        else: txt = 'S%s %s' % (fs(q[0]), 'CL' if abs(q[1]) < 1e-6 else ('L' if q[1] > 0 else 'R') + fs(abs(q[1])))
        if K == 'NAC' and cls not in 'LR': txt += ' E1' if pos[k, 0] > 0 else ' E2'
        G = min(2.0 * tf, 2500.0); img, ox, oy = tag_img(txt, h, G)
        n0 = nrm[k].astype(np.float64); r, u = frame(n0, cls)
        p0 = pos[k].astype(np.float64)
        ok_, n = place(p0, n0, r, u, img, G, ox, oy, min_frac=0.6, ksrc=k, ptol=0.02 + 0.3 * h)
        if ok_: nt['ok'] += 1
        elif n == -1: nt['overlap'] += 1
        else: nt['cut'] += 1
log('tags', nt)

# ------------------------------------------------------------------ composite, pad, write
col = dcol + (1 - dal[:, None]) * col
src = np.asarray(Image.open('/mnt/user-data/uploads/do328jet/_xfer/tl/DO328_%s_COMP.PNG' % K).convert('RGB'), np.float32).reshape(-1, 3) / 255.0
src[:, 1] = np.maximum(src[:, 1], 0.6)          # semi-matte everywhere (gloss paint washed the text out in the previews)
comp = ccol + (1 - cal[:, None]) * src
del dcol, ccol
dist, ind = ndimage.distance_transform_edt(~cv2, return_indices=True)
flat = (ind[0] * N + ind[1]).reshape(-1); near = (dist <= 24).reshape(-1); del ind, dist
col = np.where(cov[:, None], col, np.where(near[:, None], col[flat], 0.5))          # 24 px padding, then neutral grey
comp = np.where(cov[:, None], comp, np.where(near[:, None], comp[flat], src))       # the deployed COMP beyond the padding
alb8 = np.clip(np.round(col * 255), 0, 255).astype(np.uint8).reshape(N, N, 3)
cmp8 = np.clip(np.round(comp * 255), 0, 255).astype(np.uint8).reshape(N, N, 3)
Image.fromarray(alb8).save(os.path.join(OUTD, 'DO328_%s_ALBD.PNG' % K), optimize=False)
Image.fromarray(cmp8).save(os.path.join(OUTD, 'DO328_%s_COMP.PNG' % K), optimize=False)
Image.fromarray(alb8).resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUTD, 'prev_%s_ALBD_1k.png' % K))
json.dump({'set': K, 'tags': nt, 'special': [list(map(str, x)) for x in placed_special], 'overlap_texels': int((cfl > 0).sum())},
          open(os.path.join(OUTD, 'compose_%s.json' % K), 'w'), indent=1)
log('done')
