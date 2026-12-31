# House livery round 4 helpers (2026-11-12). Side-elevation canvases in STA / WL (same mapping as _livery_concept.py:
# u = (STA - 1.3) / 22.2, v = (WL - 0.3) / 8.0), one image per part (fus / fin / nac) and side (LH / RH).
# Anything that has a reading direction (text, badges, compass rose, arrows) is built as a VIEW-SPACE layer and flipped for RH,
# because the RH viewer sees the canvas mirrored (aft on the left).
import json, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage

S2 = 0.004; Y0, Z1 = 1.3, 8.3; W2, H2 = 5550, 2000
D = '/home/claude/do328/livery4/'
FD = '/mnt/user-data/uploads/do328jet/fonts/'
INTER = '/usr/share/fonts/opentype/inter/'
F_DIN, F_DINB = FD + 'D-DIN.otf', FD + 'D-DIN-Bold.otf'
F_DINC, F_DINCB = FD + 'D-DINCondensed.otf', FD + 'D-DINCondensed-Bold.otf'
F_DINX, F_DINXB = FD + 'D-DINExp.otf', FD + 'D-DINExp-Bold.otf'
F_IBI = INTER + 'InterDisplay-BlackItalic.otf'; F_IXBI = INTER + 'InterDisplay-ExtraBoldItalic.otf'
F_MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'


def X(s): return (s - Y0) / S2
def Yp(w): return (Z1 - w) / S2
def M(m): return m / S2


# --- part masks from the side elevation (elev_id.png, 5 mm / px), resampled to the canvas --------------------------------------
def _masks():
    im = np.asarray(Image.open(D + 'elev_id.png').convert('RGBA')).astype(int); al = im[..., 3] > 128; c = im[..., :3]
    def m(rgbs, tol=3):
        out = np.zeros(al.shape, bool)
        for rgb in rgbs: out |= al & (np.abs(c - np.array(rgb)).max(-1) <= tol)
        return out
    fus = m([(255, 255, 255), (254, 254, 254), (237, 249, 255), (238, 250, 255), (89, 108, 137)])
    fin = m([(196, 225, 255), (195, 224, 255), (196, 224, 255)])
    nac = m([(179, 179, 188), (178, 178, 187)])
    def up(a): return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((W2, H2), Image.BILINEAR)) > 127
    return {'fus': up(fus), 'fin': up(fin), 'nac': up(nac)}
MASK = _masks()


class Sheet:
    def __init__(self, side, base):
        self.side = side; self.im = Image.new('RGB', (W2, H2), tuple(base)); self.d = ImageDraw.Draw(self.im)
    def poly(self, pts, fill=None, outline=None, width=0):
        self.d.polygon([(X(s), Yp(w)) for s, w in pts], fill=fill, outline=outline, width=int(round(M(width))) if width else 1)
    def line(self, pts, fill, width):
        self.d.line([(X(s), Yp(w)) for s, w in pts], fill=fill, width=max(1, int(round(M(width)))), joint='curve')
    def rect(self, s0, w0, s1, w1, fill=None, outline=None, width=0):
        self.d.rectangle([X(s0), Yp(w1), X(s1), Yp(w0)], fill=fill, outline=outline, width=int(round(M(width))) if width else 0)
    def ellipse(self, cs, cw, rs, rw, fill=None, outline=None, width=0):
        self.d.ellipse([X(cs - rs), Yp(cw + rw), X(cs + rs), Yp(cw - rw)], fill=fill, outline=outline, width=int(round(M(width))) if width else 0)
    def paste(self, layer, s, w, anchor='mm'):
        """paste a VIEW-SPACE RGBA layer centred at (s, w); flipped for RH"""
        if self.side == 'RH': layer = layer.transpose(Image.FLIP_LEFT_RIGHT)
        lw, lh = layer.size; x, y = X(s), Yp(w)
        x0 = int(round(x - lw / 2)) if anchor[0] == 'm' else int(round(x)) if anchor[0] == 'l' else int(round(x - lw))
        y0 = int(round(y - lh / 2))
        self.im.paste(layer, (x0, y0), layer)
    def fill_mask(self, mask, col):
        a = np.array(self.im); a[mask] = col; self.im = Image.fromarray(a); self.d = ImageDraw.Draw(self.im)
    def save(self, path): self.im.save(path)


# --- paths --------------------------------------------------------------------------------------------------------------------------
def catmull(pts, n=12):
    P = np.array(pts, float); P = np.vstack([P[0], P, P[-1]]); out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return np.array(out)

def offset(path, d):
    """offset to the right of travel (travel aft = +STA -> right = down)"""
    P = np.asarray(path, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    N = np.c_[T[:, 1], -T[:, 0]]; return P + d * N

def arclen(P):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]

def dashes(P, dash, gap, phase=0.0):
    L = arclen(P); per = dash + gap; segs = []; cur = []
    for p, l in zip(P, L):
        on = ((l + phase) % per) < dash
        if on: cur.append(tuple(p))
        elif cur:
            if len(cur) > 1: segs.append(cur)
            cur = []
    if len(cur) > 1: segs.append(cur)
    return segs

def resample(P, step=0.01):
    L = arclen(P); t = np.arange(0, L[-1], step)
    return np.c_[np.interp(t, L, P[:, 0]), np.interp(t, L, P[:, 1])]


# --- view-space layers -----------------------------------------------------------------------------------------------------------
def text_layer(txt, em_m, font, fill, track_m=0.0, xscale=1.0, skew=0.0, stroke_m=0.0, stroke_fill=None, shadow=None):
    """shadow = (dx_m, dy_m, colour) in view space (+x right, +y down)"""
    fnt = ImageFont.truetype(font, max(8, int(round(M(em_m))))); tr = M(track_m); sw = int(round(M(stroke_m)))
    pad = int(M(em_m) * 0.6) + sw + 8
    wid = sum(fnt.getlength(ch) for ch in txt) + tr * (len(txt) - 1)
    asc, desc = fnt.getmetrics()
    W, H = int(wid + 2 * pad), int(asc + desc + 2 * pad)
    def draw(col, scol):
        L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); x = pad
        for ch in txt:
            d.text((x, pad), ch, font=fnt, fill=col, stroke_width=sw, stroke_fill=scol); x += fnt.getlength(ch) + tr
        return L
    L = draw(fill, stroke_fill)
    if shadow:
        dx, dy, sc = shadow; S_ = draw(sc, sc); base = Image.new('RGBA', (W + abs(int(M(dx))) * 2, H + abs(int(M(dy))) * 2), (0, 0, 0, 0))
        ox, oy = abs(int(M(dx))), abs(int(M(dy)))
        base.alpha_composite(S_, (ox + int(M(dx)), oy + int(M(dy)))); base.alpha_composite(L, (ox, oy)); L = base
    bb = L.getbbox(); L = L.crop(bb)
    if xscale != 1.0: L = L.resize((int(L.size[0] * xscale), L.size[1]), Image.LANCZOS)
    if skew:
        w_, h_ = L.size; ex = int(abs(skew) * h_)
        L = L.transform((w_ + ex, h_), Image.AFFINE, (1, skew, -skew * h_, 0, 1, 0), Image.BICUBIC)
    return L

def layer(w_m, h_m):
    L = Image.new('RGBA', (int(M(w_m)), int(M(h_m))), (0, 0, 0, 0)); return L, ImageDraw.Draw(L)

def stack_v(layers, gap_m=0.0, align='m'):
    W = max(l.size[0] for l in layers); H = sum(l.size[1] for l in layers) + int(M(gap_m)) * (len(layers) - 1)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); y = 0
    for l in layers:
        x = (W - l.size[0]) // 2 if align == 'm' else 0; out.alpha_composite(l, (x, y)); y += l.size[1] + int(M(gap_m))
    return out


# --- 2D preview: art over the elevation shading ----------------------------------------------------------------------------------
def preview(tag, arts, side, out):
    idm = np.asarray(Image.open(D + 'elev_id.png').convert('RGBA')).astype(int); al = idm[..., 3] > 128; c = idm[..., :3]
    sh = np.asarray(Image.open(D + 'elev_shade.png').convert('RGBA')).astype(float)
    def m(rgbs, tol=3):
        o = np.zeros(al.shape, bool)
        for rgb in rgbs: o |= al & (np.abs(c - np.array(rgb)).max(-1) <= tol)
        return o
    lum = sh[..., :3].mean(-1) / 255.0; lum = np.clip(0.62 + 0.55 * (lum - lum[al].mean()), 0.38, 1.12)[..., None]
    res = np.full(sh.shape[:2] + (3,), 255.0); res[al] = sh[..., :3][al]
    groups = {'fus': m([(255, 255, 255), (254, 254, 254), (237, 249, 255), (238, 250, 255)]),
              'fin': m([(196, 225, 255), (195, 224, 255), (196, 224, 255), (195, 224, 254)]),
              'nac': m([(179, 179, 188), (178, 178, 187), (179, 179, 187)]),
              'wing': m([(218, 218, 218), (217, 217, 217), (203, 203, 203), (204, 204, 204)])}
    for k, mask in groups.items():
        a = np.asarray(arts[k].resize((idm.shape[1], idm.shape[0]), Image.LANCZOS)).astype(float) if k in arts else np.full(res.shape, 236.0)
        res[mask] = (a * lum)[mask]
    img = Image.fromarray(np.clip(res, 0, 255).astype(np.uint8))
    if side == 'RH': img = img.transpose(Image.FLIP_LEFT_RIGHT)
    img.save(out)
    return img
