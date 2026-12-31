# FUSELAGE UV r4: painter template (layout + guide lines), TEST LIVERY painted flat in 2D on the template, and a GRID texture
#   usage: python3 uvf_sheet4.py <dir with report.json + uvf_dump.npz> <out dir> [tag]
import sys, json, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
D = sys.argv[1]; OUTD = sys.argv[2]; TAG = sys.argv[3] if len(sys.argv) > 3 else 'r4'
RJ = json.load(open(D + '/report.json')); MP = RJ['map']; EDG = RJ['edges']
Z = np.load(D + '/uvf_dump.npz'); names = sorted(k[4:] for k in Z.files if k.startswith('uv__'))
S = 4096; F = '/usr/share/fonts/truetype/dejavu/'
def font(sz, b=True): return ImageFont.truetype(F + ('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf'), int(sz))
COL = {1: (120, 170, 230), 2: (120, 200, 140), 5: (220, 70, 70), 6: (160, 160, 160), 7: (90, 90, 90), 0: (255, 0, 255)}
k = MP['k']; MARG = MP['MARG']; UMIN = MP['UMIN']; UMAX = MP['UMAX']; V0 = {1: MP['LH_v0'], 2: MP['RH_v0']}
def U(sta, g): return MARG + (sta - UMIN) * k if g == 1 else MARG + (UMAX - sta) * k
def V(g, v): return V0[g] + v * k
def px(u, v): return (u * S, (1 - v) * S)
def polys():
    for n in names:
        uv = Z['uv__' + n]; ls = Z['ls__' + n]; lt = Z['lt__' + n]; gc = Z['gc__' + n]
        for f in range(len(ls)):
            yield n, int(gc[f]), [(float(a) * S, (1.0 - float(b)) * S) for a, b in uv[ls[f]:ls[f] + lt[f]]]
mask = Image.new('L', (S, S), 0); dm = ImageDraw.Draw(mask)
lay = Image.new('RGB', (S, S), (255, 255, 255)); dl = ImageDraw.Draw(lay)
for n, g, pts in polys():
    dl.polygon(pts, fill=COL.get(g, (255, 0, 255)))
    if g in (1, 2, 5): dm.polygon(pts, fill=255)
ys = np.array(EDG['y'])
def guides(dr, col_c=(40, 40, 40), lab=True):
    for g in (1, 2):
        # fuselage centre line v = 0 and 1 m station ticks (5 m labelled)
        u0, u1 = sorted((U(UMIN, g), U(UMAX, g)))
        y0 = px(0, V(g, 0))[1]; dr.line([(u0 * S, y0), (u1 * S, y0)], fill=col_c, width=3)
        for sta in range(int(math.ceil(UMIN)), int(UMAX) + 1):
            x = U(sta, g) * S; L = 26 if sta % 5 == 0 else 12; dr.line([(x, y0 - L), (x, y0 + L)], fill=col_c, width=3 if sta % 5 == 0 else 2)
            if lab and sta % 5 == 0: dr.text((x + 5, y0 + 6), 'STA %d' % sta, font=font(22), fill=col_c)
guides(dl)
lab = {1: 'LH SIDE  - seen from the left, nose LEFT, crown on top', 2: 'RH SIDE  - seen from the right, nose RIGHT, crown on top'}
yb = (1 - RJ['sides']['free_top_v']) * S + 60
for i, g in enumerate((1, 2)):
    dl.text((60, yb + i * 80), ('TOP:     ' if g == 1 else 'BELOW: ') + lab[g], font=font(54), fill=(10, 10, 10))
dl.text((60, yb + 180), 'black line = fuselage centre line (v = 0, level with the section centre); ticks = stations every 1 m. Red = doors / hatches / window retainers mapped in place.', font=font(34, False), fill=(40, 40, 40))
dl.text((60, yb + 230), 'Grey = other parts (door insides, stairs, frames, APU ...) at the same texel density; dark grey = hidden faces at 1/8.  %d px per metre at 8192.' % RJ['px_per_m'], font=font(34, False), fill=(40, 40, 40))
lay.save(OUTD + '/uvf_%s_layout.png' % TAG)
# ---- test livery: blue cheatline + red pinstripe under the windows, dark belly, titles, registration
d = RJ['px_per_m']; L = Image.new('RGB', (S, S), (245, 246, 248)); dv = ImageDraw.Draw(L)
for g in (1, 2):
    u0, u1 = sorted((U(UMIN, g), U(UMAX, g)))
    vlo = RJ['sides']['LH_v_m' if g == 1 else 'RH_v_m'][0] - 0.02
    for v0, v1, c in ((-0.20, 0.02, (20, 60, 150)), (-0.30, -0.26, (200, 30, 40)), (vlo, -1.30, (40, 48, 64))):
        a = px(u0, V(g, v1)); b = px(u1, V(g, v0)); dv.rectangle([a[0], a[1], b[0], b[1]], fill=c)
    for txt, sta, vb, h, col in (('DORNIER 328JET', 6.0, 0.55, 0.30, (20, 60, 150)), ('N328DJ', 18.0, 0.12, 0.24, (30, 30, 30))):
        ft = font(h * d * S / 8192); w = dv.textlength(txt, font=ft); x = U(sta, g) * S; yb = px(0, V(g, vb + h))[1]
        dv.text((x if g == 1 else x - w, yb), txt, font=ft, fill=col)
L.save(OUTD + '/uvf_%s_testlivery.png' % TAG)
Image.composite(L, Image.new('RGB', (S, S), (255, 255, 255)), mask).save(OUTD + '/uvf_%s_testlivery_masked.png' % TAG)
# ---- grid: v every 0.25 m (bold every 1 m, red = centre line), stations every 1 m (bold every 5 m)
G = Image.new('RGB', (S, S), (250, 250, 250)); dg = ImageDraw.Draw(G)
for g in (1, 2):
    u0, u1 = sorted((U(UMIN, g), U(UMAX, g)))
    for i in range(-14, 13):
        v = i * 0.25; yy = px(0, V(g, v))[1]; bold = i % 4 == 0
        dg.line([(u0 * S, yy), (u1 * S, yy)], fill=(200, 30, 30) if i == 0 else ((40, 120, 40) if bold else (150, 205, 150)), width=6 if bold else 2)
    for sta in range(int(math.ceil(UMIN)), int(UMAX) + 1):
        xx = U(sta, g) * S; bold = sta % 5 == 0
        dg.line([(xx, px(0, V(g, 3.2))[1]), (xx, px(0, V(g, -3.2))[1])], fill=(30, 60, 160) if bold else (150, 170, 225), width=6 if bold else 2)
        if bold: dg.text((xx + 8, px(0, V(g, 0.05))[1] - 30), 'STA %d' % sta, font=font(26), fill=(30, 60, 160))
G.save(OUTD + '/uvf_%s_grid.png' % TAG)
print('sheet4 ok', d)
# ---- check texture: livery on the side template (dilated 3 px like a Painter export), MAGENTA everywhere else
from PIL import ImageFilter
Image.composite(L, Image.new('RGB', (S, S), (255, 0, 255)), mask.filter(ImageFilter.MaxFilter(7))).save(OUTD + '/uvf_%s_check.png' % TAG)
# livery dilated the same way for the 3D renders (no white seams at the template edges)
print('check ok')
