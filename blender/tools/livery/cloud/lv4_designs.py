# House livery round 4 (2026-11-12) - SHORT CALL SIMULATIONS, four directions the author picked from the r4 idea list:
#   FOURBARS  (2) navy, four gold captain's-stripe bars from the nose sweeping up the fin, own pilot-wings badge with SC
#   HOLDSHORT (3) white over asphalt; hold-short marking (2 solid + 2 dashed yellow) as the cheatline; location / direction sign titles;
#                 the fin is a location sign (black, yellow border, SC); red mandatory-style sign carries the REG
#   APPROACH  (6) chart paper; magenta inbound course + localizer feather, DME arcs, fix symbols; compass rose with SC on the fin
#   MEMPHIS   (7) late-90s pop: white over a grape belly band with a squiggle edge, confetti shapes, chunky italic titles
# Original designs only (no real airline / maker marks, no copy of any chart provider's layout); REG stays a placeholder.
# Fonts: D-DIN family (SIL OFL, already in the repo), Inter Display (SIL OFL).
# Usage: python3 lv4_designs.py <NAME|all>  -> out/<NAME>_{fus,fin,nac}_{LH,RH}.png + <NAME>_cfg.json + previews
import sys, os, json, math, random, numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, '/home/claude/do328/livery4')
from lv4lib import *

OUT = D + 'out/'; os.makedirs(OUT, exist_ok=True)


def reg_box(sh, s, w, col, fill=None, em=0.075):
    """REG placeholder: dashed box + 'REG'"""
    s0, s1, w0, w1 = s - 0.80, s + 0.80, w - 0.10, w + 0.10
    if fill: sh.rect(s0, w0, s1, w1, fill=fill)
    for seg in dashes(resample(np.array([(s0, w0), (s1, w0), (s1, w1), (s0, w1), (s0, w0)], float)), 0.06, 0.035):
        sh.line(seg, col, 0.008)
    sh.paste(text_layer('REG', em, F_DINB, col, track_m=0.02), s, w)


# ============================================================ 2  FOUR BARS ======================================================
NAVY, GOLD, GOLD_D, GREY, WHITE = (18, 30, 58), (214, 168, 62), (150, 112, 34), (190, 195, 202), (246, 247, 249)
FB_PATH = catmull([(2.45, 2.12), (4.0, 2.19), (6.0, 2.20), (14.0, 2.20), (15.6, 2.24), (16.9, 2.42), (17.9, 2.82), (18.45, 3.35),
                   (18.85, 3.95), (19.25, 4.55), (19.75, 5.25), (20.6, 6.2), (21.3, 7.05), (21.62, 7.45)], 16)

def wings_badge(scale=1.0):
    """our own pilot-wings: a gold disc with SC, four tapered feather tiers each side (view space)"""
    L, d = layer(1.70 * scale, 0.78 * scale); W_, H_ = L.size; cx, cy = W_ / 2, H_ / 2; k = M(scale)
    for side in (-1, 1):
        for i in range(4):                       # tiers from the top: longest first
            ln = (0.80 - 0.13 * i) * k; t0 = (0.075 - 0.008 * i) * k; y = cy - 0.20 * k + i * 0.115 * k
            x0 = cx + side * 0.20 * k; x1 = cx + side * (0.20 * k + ln)
            tip_up = (0.10 - 0.025 * i) * k
            pts = [(x0, y - t0), (x1 - side * 0.06 * k, y - t0 - tip_up), (x1, y - tip_up * 0.6), (x1 - side * 0.05 * k, y + t0 * 0.4 - tip_up * 0.4), (x0, y + t0)]
            d.polygon(pts, fill=GOLD, outline=GOLD_D, width=max(1, int(0.008 * k)))
            for f in np.linspace(0.25, 0.85, 5):  # feather nicks
                xf = x0 + side * f * (abs(x1 - x0) - 0.05 * k); yf = y - tip_up * f
                d.line([(xf, yf - t0 * 0.7), (xf + side * 0.03 * k, yf + t0 * 0.5)], fill=GOLD_D, width=max(1, int(0.006 * k)))
    r = 0.26 * k
    d.ellipse([cx - r, cy - r - 0.02 * k, cx + r, cy + r - 0.02 * k], fill=GOLD, outline=GOLD_D, width=int(0.014 * k))
    d.ellipse([cx - r * 0.82, cy - r * 0.82 - 0.02 * k, cx + r * 0.82, cy + r * 0.82 - 0.02 * k], outline=NAVY, width=int(0.010 * k))
    t = text_layer('SC', 0.30 * scale, F_DINXB, NAVY, track_m=0.01 * scale)
    L.alpha_composite(t, (int(cx - t.size[0] / 2), int(cy - 0.02 * k - t.size[1] / 2)))
    return L

def fourbars(side):
    fus = Sheet(side, NAVY); fin = Sheet(side, NAVY); nac = Sheet(side, NAVY)
    belly = [(1.3, 1.74), (6.0, 1.72), (15.4, 1.72), (17.5, 2.02), (19.5, 2.52), (21.5, 2.92), (23.5, 3.25), (23.5, 0.3), (1.3, 0.3)]
    fus.poly(belly, fill=GREY)
    fus.line(catmull([(1.3, 1.80), (6.0, 1.78), (15.4, 1.78), (17.5, 2.08), (19.5, 2.58), (21.5, 2.98), (23.5, 3.31)], 12), GOLD, 0.018)
    # four bars: equal 55 mm stripes, 35 mm gaps; each lower bar starts a little further aft (raked front like a stack of braid)
    for k, off in enumerate((-0.2025, -0.0675, 0.0675, 0.2025)):     # 85 mm bars, 50 mm gaps
        P = offset(FB_PATH, off); P = P[P[:, 0] >= 2.45 + 0.12 * k]
        for sh in (fus, fin): sh.line(P, GOLD, 0.085)
    # titles
    t = text_layer('SHORT CALL', 0.42, F_DINXB, WHITE, track_m=0.05)
    fus.paste(t, 12.95, 3.36)
    fus.paste(text_layer('SIMULATIONS', 0.155, F_DINXB, GOLD, track_m=0.11), 12.95, 3.06)
    reg_box(fus, 19.05, 2.86, WHITE)
    fin.paste(wings_badge(0.95), 21.05, 5.40)
    nac.rect(7.22, 1.5, 7.30, 4.0, fill=GOLD)
    for s in (9.70, 9.80, 9.90, 10.00): nac.rect(s, 1.5, s + 0.03, 4.0, fill=GOLD)
    return {'fus': fus, 'fin': fin, 'nac': nac}, {'wing': (0.80, 0.81, 0.83), 'ht': (0.006, 0.012, 0.042), 'rough': 0.28}


# ============================================================ 3  HOLD SHORT =====================================================
ASPH, YEL, BLK, RED = (46, 48, 52), (242, 192, 0), (20, 20, 22), (196, 28, 36)
HS_EDGE = catmull([(1.3, 1.92), (2.4, 2.10), (4.0, 2.24), (6.0, 2.27), (15.2, 2.27), (16.8, 2.40), (18.4, 2.70), (20.0, 2.95),
                   (21.6, 3.12), (23.5, 3.30)], 16)

def poly_mask(pts):
    m = Image.new('L', (W2, H2), 0); ImageDraw.Draw(m).polygon([(X(s), Yp(w)) for s, w in pts], fill=255)
    return np.asarray(m) > 0

def grain(sh, mask, amp=7, seed=3):
    rng = np.random.default_rng(seed); n = rng.normal(0, 1, (H2 // 4 + 1, W2 // 4 + 1)).astype(np.float32)
    n = np.asarray(Image.fromarray(n).resize((W2, H2), Image.BILINEAR)) + 0.6 * rng.normal(0, 1, (H2, W2)).astype(np.float32)
    a = np.array(sh.im).astype(np.float32); a[mask] += amp * n[mask][:, None]; sh.im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); sh.d = ImageDraw.Draw(sh.im)

def arrow_pts(cx, cy, size, left):
    s = -1 if left else 1; h = size / 2
    return [(cx + s * size * 0.55, cy), (cx + s * 0.05 * size, cy - h * 0.95), (cx + s * 0.05 * size, cy - h * 0.38), (cx - s * size * 0.55, cy - h * 0.38),
            (cx - s * size * 0.55, cy + h * 0.38), (cx + s * 0.05 * size, cy + h * 0.38), (cx + s * 0.05 * size, cy + h * 0.95)]

def sign_array(side, h=0.40):
    """location sign SHORT CALL (yellow on black, yellow border) + direction sign SIMULATIONS with an arrow to the nose"""
    k = M(1.0); hp = int(M(h))
    t1 = text_layer('SHORT CALL', 0.34, F_DINCB, YEL, track_m=0.025)
    w1 = t1.size[0] + int(M(0.30)); A = Image.new('RGBA', (w1, hp), BLK + (255,)); da = ImageDraw.Draw(A)
    b = int(M(0.035)); bw = int(M(0.026)); da.rectangle([b, b, w1 - b - 1, hp - b - 1], outline=YEL, width=bw)
    A.alpha_composite(t1, ((w1 - t1.size[0]) // 2, (hp - t1.size[1]) // 2))
    t2 = text_layer('SIMULATIONS', 0.30, F_DINCB, BLK, track_m=0.02)
    aw = int(M(0.34)); w2 = t2.size[0] + aw + int(M(0.36)); B = Image.new('RGBA', (w2, hp), YEL + (255,)); db = ImageDraw.Draw(B)
    db.rectangle([0, 0, w2 - 1, hp - 1], outline=BLK, width=int(M(0.012)))
    nose_left = (side == 'LH')
    if nose_left:
        db.polygon(arrow_pts(int(M(0.12)) + aw / 2, hp / 2, aw, True), fill=BLK); B.alpha_composite(t2, (int(M(0.12)) + aw + int(M(0.10)), (hp - t2.size[1]) // 2))
    else:
        db.polygon(arrow_pts(w2 - int(M(0.12)) - aw / 2, hp / 2, aw, False), fill=BLK); B.alpha_composite(t2, (int(M(0.14)), (hp - t2.size[1]) // 2))
    out = Image.new('RGBA', (w1 + w2, hp), (0, 0, 0, 0))
    if nose_left: out.alpha_composite(B, (0, 0)); out.alpha_composite(A, (w2, 0))
    else: out.alpha_composite(A, (0, 0)); out.alpha_composite(B, (w1, 0))
    return out

def holdshort(side):
    fus = Sheet(side, WHITE); fin = Sheet(side, BLK); nac = Sheet(side, WHITE)
    band = [tuple(p) for p in HS_EDGE] + [(23.5, 0.3), (1.3, 0.3)]
    fus.poly(band, fill=ASPH); grain(fus, poly_mask(band))
    # hold-short marking just below the edge: 2 solid (taxiway side) over 2 dashed (runway side), 60 mm lines
    for off in (0.10, 0.20): fus.line(offset(HS_EDGE, off), YEL, 0.06)
    for off in (0.33, 0.43):
        for seg in dashes(resample(offset(HS_EDGE, off)), 0.45, 0.45): fus.line(seg, YEL, 0.06)
    SA = sign_array(side, 0.38); fus.paste(SA, 11.0 + SA.size[0] * S2 / 2, 3.375)
    # red mandatory-style sign carries the REG placeholder (white, black outline)
    R = Image.new('RGBA', (int(M(1.50)), int(M(0.34))), RED + (255,))
    t = text_layer('REG', 0.24, F_DINCB, (255, 255, 255), track_m=0.03, stroke_m=0.010, stroke_fill=BLK)
    R.alpha_composite(t, ((R.size[0] - t.size[0]) // 2, (R.size[1] - t.size[1]) // 2)); fus.paste(R, 18.95, 3.08)
    # fin = location sign: black, yellow border inset 0.10-0.16 m, closed at WL 4.05; SC in yellow
    fm = ndimage.binary_fill_holes(ndimage.binary_closing(MASK['fin'], iterations=6)); dist = ndimage.distance_transform_edt(fm) * S2
    yy = Z1 - np.arange(H2)[:, None] * S2 + 0 * np.arange(W2)[None, :]
    ring = fm & (dist >= 0.10) & (dist <= 0.16) & (yy >= 4.05)
    a = np.array(fin.im); a[ring] = YEL; fin.im = Image.fromarray(a); fin.d = ImageDraw.Draw(fin.im)
    xs = np.where(fm[int(round(Yp(4.05)))])[0]
    fin.line([(Y0 + xs.min() * S2 + 0.13, 4.08), (Y0 + xs.max() * S2 - 0.13, 4.08)], YEL, 0.06)
    fin.paste(text_layer('SC', 1.45, F_DINCB, YEL, track_m=0.04), 20.95, 5.55)
    # nacelle: a small hold-short (2 solid + 2 dashed) round the intake end
    for s in (7.48, 7.58): nac.rect(s, 1.5, s + 0.05, 4.0, fill=YEL)
    for s in (7.71, 7.81):
        for w in np.arange(1.9, 3.8, 0.24): nac.rect(s, w, s + 0.05, w + 0.12, fill=YEL)
    nac.rect(7.12, 1.5, 7.27, 4.0, fill=BLK)
    return {'fus': fus, 'fin': fin, 'nac': nac}, {'wing': (0.80, 0.80, 0.82), 'ht': (0.80, 0.80, 0.82), 'rough': 0.32}


# ============================================================ 6  APPROACH PLATE =================================================
PAPER, INK, INK2, MAG = (246, 245, 239), (28, 44, 80), (150, 166, 192), (196, 32, 140)
CRS_WL = 2.42

def maltese(d, cx, cy, r, col):
    for a in range(4):
        th = math.radians(a * 90); c, s_ = math.cos(th), math.sin(th)
        P = [(0, 0), (r, -0.45 * r), (0.78 * r, 0), (r, 0.45 * r)]
        d.polygon([(cx + x * c - y * s_, cy + x * s_ + y * c) for x, y in P], fill=col)

def compass_rose(side, R=0.95):
    L, d = layer(2 * R + 0.5, 2 * R + 0.5); cx, cy = L.size[0] / 2, L.size[1] / 2; r = M(R)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=INK, width=int(M(0.034)))
    for deg in range(0, 360, 5):
        ln = 0.13 if deg % 10 == 0 else 0.07; th = math.radians(deg)
        d.line([(cx + math.sin(th) * r, cy - math.cos(th) * r), (cx + math.sin(th) * (r - M(ln)), cy - math.cos(th) * (r - M(ln)))], fill=INK, width=int(M(0.012 if deg % 10 == 0 else 0.008)))
    lab = {0: 'N', 30: '3', 60: '6', 90: 'E', 120: '12', 150: '15', 180: 'S', 210: '21', 240: '24', 270: 'W', 300: '30', 330: '33'}
    for deg, t in lab.items():
        tl = text_layer(t, 0.17, F_DINB, INK).rotate(-deg, expand=True, resample=Image.BICUBIC); th = math.radians(deg); rr = r - M(0.27)
        L.alpha_composite(tl, (int(cx + math.sin(th) * rr - tl.size[0] / 2), int(cy - math.cos(th) * rr - tl.size[1] / 2)))
    hdg = 40 if side == 'LH' else 320                       # needle parallel to the fin leading edge as seen from each side
    th = math.radians(hdg); ux, uy = math.sin(th), -math.cos(th); rn = r - M(0.40)
    d.line([(cx - ux * rn, cy - uy * rn), (cx + ux * (rn - M(0.10)), cy + uy * (rn - M(0.10)))], fill=MAG, width=int(M(0.05)))
    tip = (cx + ux * rn, cy + uy * rn); px, py = -uy, ux
    d.polygon([tip, (tip[0] - ux * M(0.16) + px * M(0.07), tip[1] - uy * M(0.16) + py * M(0.07)), (tip[0] - ux * M(0.16) - px * M(0.07), tip[1] - uy * M(0.16) - py * M(0.07))], fill=MAG)
    rd = M(0.27); d.ellipse([cx - rd, cy - rd, cx + rd, cy + rd], fill=PAPER, outline=INK, width=int(M(0.012)))
    t = text_layer('SC', 0.36, F_DINXB, INK, track_m=0.01); L.alpha_composite(t, (int(cx - t.size[0] / 2), int(cy - t.size[1] / 2)))
    return L

def approach(side):
    fus = Sheet(side, PAPER); fin = Sheet(side, PAPER); nac = Sheet(side, PAPER)
    # DME arcs about a station below and aft of the aircraft
    cxs, cws = 26.0, -9.5
    for rad, lab in ((13.0, 'D13'), (16.0, 'D16'), (19.0, 'D19'), (22.0, 'D22')):
        th = np.linspace(math.radians(95), math.radians(165), 900)
        P = np.c_[cxs + rad * np.cos(th), cws + rad * np.sin(th)]
        for seg in dashes(P, 0.40, 0.10): fus.line(seg, (96, 116, 158), 0.024)
        i = np.argmin(np.abs(P[:, 1] - 3.62)); fus.paste(text_layer(lab, 0.11, F_DINB, (96, 116, 158)), P[i, 0] + 0.16, 3.62)
    # navy profile band on the belly with a magenta pinline
    belly = catmull([(1.3, 1.80), (6.0, 1.78), (15.4, 1.78), (17.5, 2.08), (19.5, 2.58), (21.5, 2.98), (23.5, 3.31)], 12)
    fus.poly([tuple(p) for p in belly] + [(23.5, 0.3), (1.3, 0.3)], fill=INK); fus.line(offset(belly, -0.035), MAG, 0.022)
    # inbound course (magenta) with the arrowhead at the nose, localizer feather aft
    fus.line([(3.15, CRS_WL), (19.7, CRS_WL)], MAG, 0.065)
    fus.poly([(2.70, CRS_WL), (3.25, CRS_WL + 0.15), (3.25, CRS_WL - 0.15)], fill=MAG)
    fus.poly([(16.0, CRS_WL), (18.75, CRS_WL + 0.32), (19.7, CRS_WL)], outline=INK, width=0.022)
    fus.poly([(16.0, CRS_WL), (18.75, CRS_WL - 0.32), (19.7, CRS_WL)], fill=INK)
    # fixes: ONCAL (triangle), SHORT (FAF maltese cross, 2500 at or above), RSRVE (triangle)
    def tri(s):
        fus.poly([(s, CRS_WL + 0.16), (s - 0.15, CRS_WL - 0.09), (s + 0.15, CRS_WL - 0.09)], fill=PAPER, outline=INK, width=0.024)
    tri(6.15); tri(15.0)
    for s, nm in ((6.15, 'ONCAL'), (13.3, 'SHORT'), (15.0, 'RSRVE')): fus.paste(text_layer(nm, 0.16, F_DINB, INK, track_m=0.015), s, CRS_WL - 0.27)
    L, d = layer(0.52, 0.52); maltese(d, L.size[0] / 2, L.size[1] / 2, M(0.22), INK); fus.paste(L, 13.3, CRS_WL)
    t = text_layer('2500', 0.15, F_DINB, INK); U = Image.new('RGBA', (t.size[0], t.size[1] + int(M(0.03))), (0, 0, 0, 0)); U.alpha_composite(t, (0, 0))
    ImageDraw.Draw(U).line([(0, U.size[1] - 2), (U.size[0], U.size[1] - 2)], fill=INK, width=int(M(0.010))); fus.paste(U, 13.3, CRS_WL - 0.47)
    fus.paste(text_layer('040°', 0.13, F_DINB, MAG), 3.85, CRS_WL + 0.14)
    B = text_layer('I-SCS  110.20', 0.10, F_DINB, INK, track_m=0.01); bx = Image.new('RGBA', (B.size[0] + int(M(0.08)), B.size[1] + int(M(0.07))), PAPER + (255,))
    bx.alpha_composite(B, (int(M(0.04)), int(M(0.035)))); ImageDraw.Draw(bx).rectangle([0, 0, bx.size[0] - 1, bx.size[1] - 1], outline=INK, width=int(M(0.010)))
    fus.paste(bx, 17.35, CRS_WL + 0.45)
    # titles in a thin chart-header frame
    fus.rect(11.05, 2.985, 14.85, 3.64, outline=INK, width=0.022)
    fus.paste(text_layer('SHORT CALL', 0.40, F_DINXB, INK, track_m=0.04), 12.95, 3.38)
    fus.paste(text_layer('SIMULATIONS', 0.145, F_DINXB, MAG, track_m=0.12), 12.95, 3.075)
    reg_box(fus, 19.1, 3.02, INK)
    # fin: chart border (navy, inset 0.10-0.14 m above WL 4.05, closed at the bottom) + compass rose
    fm = ndimage.binary_fill_holes(ndimage.binary_closing(MASK['fin'], iterations=6)); dist = ndimage.distance_transform_edt(fm) * S2
    yy = Z1 - np.arange(H2)[:, None] * S2 + 0 * np.arange(W2)[None, :]
    a = np.array(fin.im); a[fm & (dist >= 0.10) & (dist <= 0.14) & (yy >= 4.05)] = INK; fin.im = Image.fromarray(a); fin.d = ImageDraw.Draw(fin.im)
    xs = np.where(fm[int(round(Yp(4.05)))])[0]; fin.line([(Y0 + xs.min() * S2 + 0.12, 4.07), (Y0 + xs.max() * S2 - 0.12, 4.07)], INK, 0.04)
    fin.paste(compass_rose(side, 0.95), 20.75, 5.75)
    nac.rect(7.18, 1.5, 7.28, 4.0, fill=INK); nac.rect(7.36, 1.5, 7.41, 4.0, fill=MAG); nac.rect(9.85, 1.5, 9.92, 4.0, fill=INK)
    return {'fus': fus, 'fin': fin, 'nac': nac}, {'wing': (0.90, 0.89, 0.85), 'ht': (0.90, 0.89, 0.85), 'rough': 0.40}


# ============================================================ 7  MEMPHIS '98 ===================================================
GRAPE, PINK, MYEL, TEAL = (70, 30, 122), (255, 46, 136), (255, 207, 51), (0, 184, 176)
ME_BASE = resample(catmull([(1.3, 1.95), (2.6, 2.20), (4.5, 2.30), (15.0, 2.30), (16.8, 2.45), (18.5, 2.78), (20.5, 3.05), (23.5, 3.35)], 16), 0.01)

def wavy(P, amp, per, phase=0.0):
    L = arclen(P); return offset(P, amp * np.sin(2 * math.pi * L / per + phase)[:, None]) if False else _wv(P, amp, per, phase)

def _wv(P, amp, per, phase=0.0):
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[T[:, 1], -T[:, 0]]
    L = arclen(P); return P + (amp * np.sin(2 * math.pi * L / per + phase))[:, None] * N

def confetti(sh, mask, cols, density=6.0, seed=7, smin=0.09, smax=0.22):
    rng = random.Random(seed); ys, xs = np.nonzero(mask[::8, ::8]); pts = []
    area = mask.sum() * S2 * S2; n = int(area * density)
    for _ in range(n * 6):
        if len(pts) >= n: break
        i = rng.randrange(len(xs)); s = Y0 + xs[i] * 8 * S2 + rng.uniform(0, 8 * S2); w = Z1 - ys[i] * 8 * S2
        if any((s - a) ** 2 + (w - b) ** 2 < 0.20 ** 2 for a, b in pts[-60:]): continue
        pts.append((s, w)); col = rng.choice(cols); sz = rng.uniform(smin, smax); kind = rng.random(); rot = rng.uniform(0, 2 * math.pi)
        if kind < 0.30:                               # filled triangle
            P = [(s + sz * math.cos(rot + k * 2.094), w + sz * math.sin(rot + k * 2.094)) for k in range(3)]; sh.poly(P, fill=col)
        elif kind < 0.45:                             # outlined triangle
            P = [(s + sz * math.cos(rot + k * 2.094), w + sz * math.sin(rot + k * 2.094)) for k in range(3)]; sh.poly(P, outline=col, width=0.022)
        elif kind < 0.70:                             # squiggle
            t = np.linspace(-1, 1, 40); c_, s_ = math.cos(rot), math.sin(rot)
            P = [(s + (u * sz * 1.6) * c_ - (0.045 * math.sin(u * 3 * math.pi)) * s_, w + (u * sz * 1.6) * s_ + (0.045 * math.sin(u * 3 * math.pi)) * c_) for u in t]
            sh.line(P, col, 0.030)
        elif kind < 0.85:                             # zigzag
            c_, s_ = math.cos(rot), math.sin(rot); P = []
            for k in range(6):
                u = (k / 5 - 0.5) * sz * 2.2; v = (0.06 if k % 2 else -0.06)
                P.append((s + u * c_ - v * s_, w + u * s_ + v * c_))
            sh.line(P, col, 0.028)
        else:                                         # dot / ring
            r = sz * 0.35
            if rng.random() < 0.5: sh.ellipse(s, w, r, r, fill=col)
            else: sh.ellipse(s, w, r, r, outline=col, width=0.02)

def memphis(side, titles=True):
    fus = Sheet(side, WHITE); fin = Sheet(side, TEAL); nac = Sheet(side, GRAPE)
    edge = _wv(ME_BASE, 0.07, 1.10)
    band = [tuple(p) for p in edge] + [(23.5, 0.3), (1.3, 0.3)]
    fus.poly(band, fill=GRAPE)
    bm = poly_mask(band) & MASK['fus']
    bm = ndimage.binary_erosion(bm, iterations=int(M(0.10)))
    confetti(fus, bm, [MYEL, TEAL, PINK, WHITE], density=5.0, seed=11)
    fus.line(offset(edge, -0.12), PINK, 0.05)
    fus.line(offset(_wv(ME_BASE, 0.05, 0.55, 1.3), -0.25), TEAL, 0.022)
    if titles:
        fus.paste(text_layer('SHORT CALL', 0.52, F_IBI, GRAPE, track_m=0.01, xscale=1.12, shadow=(0.05, 0.05, PINK)), 12.95, 3.37)
        fus.paste(text_layer('SIMULATIONS', 0.15, F_IXBI, TEAL, track_m=0.10), 12.95, 3.05)
    reg_box(fus, 19.2, 3.18, GRAPE)
    fm = ndimage.binary_erosion(MASK['fin'], iterations=int(M(0.06)))
    confetti(fin, fm, [PINK, MYEL, GRAPE, WHITE], density=4.0, seed=5, smin=0.11, smax=0.26)
    fin.paste(text_layer('SC', 1.30, F_IBI, WHITE, xscale=1.05, shadow=(0.08, 0.08, GRAPE)), 20.95, 5.55)
    confetti(nac, MASK['nac'], [MYEL, TEAL, PINK, WHITE], density=6.0, seed=3)
    nac.rect(7.18, 1.5, 7.30, 4.0, fill=PINK)
    return {'fus': fus, 'fin': fin, 'nac': nac}, {'wing': (0.88, 0.88, 0.89), 'ht': (0.88, 0.88, 0.89), 'rough': 0.30}



# --- r5: text on the cabin shoulder, pre-compensated for the lateral projection ------------------------------------------------
# mean |n.x| of the fuselage side over STA 12.6-15.3 (ray casts on the main model, both sides alike; tools: flat_map.json)
SH_WL = [2.90, 2.95, 3.00, 3.05, 3.10, 3.15, 3.20, 3.25, 3.30, 3.35, 3.40, 3.45, 3.50, 3.55, 3.60, 3.65]
SH_NX = [0.945, 0.929, 0.905, 0.884, 0.862, 0.836, 0.806, 0.776, 0.750, 0.725, 0.714, 0.668, 0.649, 0.604, 0.563, 0.501]
def shoulder_layer(L, wl_c):
    """squash a view-space layer vertically so that, projected sideways onto the curved shoulder, it reads at its true height"""
    a = np.asarray(L); H = a.shape[0]
    ws = np.arange(wl_c + 0.8, wl_c - 0.8, -S2)                       # canvas rows, top -> bottom
    inv = 1.0 / np.interp(ws, SH_WL, SH_NX)
    arc = -np.cumsum(inv) * S2; arc -= np.interp(wl_c, ws[::-1], arc[::-1])   # arc length from wl_c (+ up)
    y = H / 2.0 - arc / S2                                                # source row in the text layer
    ok = (y >= 0) & (y <= H - 1)
    rows = np.clip(np.round(y[ok]).astype(int), 0, H - 1)
    out = Image.fromarray(a[rows]); w_top, w_bot = ws[ok][0], ws[ok][-1]
    return out, 0.5 * (w_top + w_bot)

def memphis2(side):
    parts, cfg = memphis(side, titles=False)
    fus = parts['fus']
    T = text_layer('SHORT CALL', 0.44, F_IBI, GRAPE, track_m=0.01, xscale=1.0, shadow=(0.04, 0.04, PINK))
    wT = T.size[0] * S2; cT = 12.47 + wT / 2          # between the wing-fairing flank (STA ~12.4) and the LH baggage door (STA 15.32)
    Ls, wm = shoulder_layer(T, 3.31); fus.paste(Ls, cT, wm)
    Ss, wm2 = shoulder_layer(text_layer('SIMULATIONS', 0.15, F_IXBI, TEAL, track_m=0.10), 3.035); fus.paste(Ss, cT, wm2)
    return parts, cfg


DESIGNS = {'FOURBARS': fourbars, 'HOLDSHORT': holdshort, 'APPROACH': approach, 'MEMPHIS': memphis, 'MEMPHIS2': memphis2}

def run(name):
    fn = DESIGNS[name]; cfg = None
    for side in ('LH', 'RH'):
        parts, cfg = fn(side)
        for k, sh in parts.items(): sh.save(OUT + '%s_%s_%s.png' % (name, k, side))
        wing = Image.new('RGB', (W2, H2), tuple(int(round(255 * (c ** (1 / 2.2)))) for c in cfg['wing']))
        arts = {k: sh.im for k, sh in parts.items()}; arts['wing'] = wing
        img = preview(name, arts, side, OUT + '%s_prev_%s.png' % (name, side))
        img.resize((img.size[0] // 2, img.size[1] // 2), Image.LANCZOS).save(OUT + '%s_prev_%s_small.jpg' % (name, side), quality=88)
    json.dump(cfg, open(OUT + '%s_cfg.json' % name, 'w'))
    print('done', name)

if __name__ == '__main__':
    a = sys.argv[1] if len(sys.argv) > 1 else 'all'
    for n in (DESIGNS if a == 'all' else [a]): run(n)
