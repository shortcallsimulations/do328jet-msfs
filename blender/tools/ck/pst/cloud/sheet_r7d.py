# r7 review sheet (local only - contains reference-photo crops): photo | r6 | r7 rows for the pillar foot / sill, the wall heights,
# the tiller and the console light.
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
R6 = '/mnt/user-data/uploads/do328jet/blender/review/pst/r6b/'; R7D = '/mnt/user-data/uploads/do328jet/blender/review/pst_r7/rend/'
CK = '/mnt/user-data/uploads/DO328 Jet/Cockpit/'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/mnt/user-data/outputs/review/ck_pillar_r7.jpg'
def font(sz, bold=False):
    for p in (['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'] if bold else []) + ['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']:
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()
F_T, F_H, F_L, F_N = font(40, True), font(30, True), font(24), font(24)
CW, CH = 760, 520
def fit(im, box=None, w=CW, h=CH):
    if isinstance(im, str): im = Image.open(im).convert('RGB')
    if box: im = im.crop(box)
    s = min(w / im.width, h / im.height); im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    c = Image.new('RGB', (w, h), (24, 24, 28)); c.paste(im, ((w - im.width) // 2, (h - im.height) // 2)); return c
def row(title, cells):
    """cells: list of (label, image)"""
    H = 50 + CH + 40; W = len(cells) * (CW + 14) + 14; im = Image.new('RGB', (W, H), (24, 24, 28)); d = ImageDraw.Draw(im)
    d.text((14, 8), title, font=F_H, fill=(255, 214, 120))
    for i, (lab, c) in enumerate(cells):
        x = 14 + i * (CW + 14); im.paste(c, (x, 50)); d.text((x + 4, 50 + CH + 6), lab, font=F_L, fill=(230, 230, 230))
    return im
def stack(parts, notes, title):
    W = max(p.width for p in parts); lines = []
    for n in notes:                                  # wrap
        words = n.split(); cur = ''
        for w_ in words:
            if len(cur) + len(w_) + 1 > 150: lines.append(cur); cur = '   ' + w_
            else: cur = (cur + ' ' + w_).strip() if not cur.startswith('   ') or cur.strip() else cur + w_
        lines.append(cur)
    H = 70 + sum(p.height for p in parts) + 34 * len(lines) + 30
    S = Image.new('RGB', (W, H), (24, 24, 28)); d = ImageDraw.Draw(S); d.text((14, 14), title, font=F_T, fill=(255, 255, 255)); y = 70
    for p in parts: S.paste(p, (0, y)); y += p.height
    for ln in lines:
        d.text((14, y + 6), ln, font=F_H if (ln and not ln.startswith(' ') and ln.endswith(':')) else F_N, fill=(220, 220, 220)); y += 34
    return S

# ---------------------------------------------------------------- assembly
import numpy as np
sys.path.insert(0, '/home/claude/do328/photosolve/post')
from pst_ovl import CAMS as OC, warp_map
from scipy.ndimage import map_coordinates
def warped(path, cam):
    c = OC[cam]; R = np.asarray(Image.open(path).convert('RGB')).astype(float); Hr, Wr = R.shape[:2]; rj, ri = warp_map(c, Wr, Hr)
    return Image.fromarray(np.clip(np.stack([map_coordinates(R[..., k], [rj, ri], order=1, mode='nearest') for k in range(3)], -1), 0, 255).astype(np.uint8))

SS = '/mnt/user-data/uploads/DO328 Jet/Cockpit/Sheepskin seats and hand mic.jpg'
def build(r7dir, r7tag, out, notes, r7cdir=None):
    S = '/home/claude/do328/pst/sheet/'
    R6, R7 = '/mnt/user-data/uploads/do328jet/blender/review/pst/r6b/r6_', r7dir + r7tag + '_'
    u6, u7 = warped(R6 + 'uhq_mat.png', 'uhq'), warped(R7 + 'uhq_mat.png', 'uhq')
    bU = (0, 575, 650, 1050)
    rows = [row('A-post foot + window sill, LH - ultra-high-quality photo vs the model through its solved camera',
                [('photo (UHQ, VIP cabin)', fit(S + 'p_uhqL.jpg')), ('r6 (now in the main file)', fit(u6, bU)), ('r7d', fit(u7, bU))])]
    b6, b7 = Image.open(R6 + 'blue_mat.png'), Image.open(R7 + 'blue_mat.png'); bB = (0, 560, 660, 1240)
    rows.append(row('LH from the blue front photo (camera solved on the panel)', [('photo (blue)', fit(S + 'p_blueL.jpg')), ('r6', fit(b6, bB)), ('r7d', fit(b7, bB))]))
    rows.append(row('LH post foot close-up', [('photo (highest quality)', fit(S + 'p_hqL.jpg', (300, 400, 1700, 1500))), ('r6', fit(R6 + 'footA_mat.png')), ('r7d', fit(R7 + 'footA_mat.png'))]))
    rows.append(row('Window sill along the side window (vents, glass lip)', [('photo (highest quality)', fit(S + 'p_hqL.jpg', (0, 820, 1250, 1300))), ('r6', fit(R6 + 'sillA_mat.png')), ('r7d', fit(R7 + 'sillA_mat.png'))]))
    rows.append(row('Sill end at the window aft corner (new in r7d) + vent close-up', [('photo (Sheepskin, LH window from behind)', fit(SS, (0, 300, 2300, 2600))), ('r7d aft end', fit(R7 + 'sillEnd_mat.png')), ('r7d vents', fit(R7 + 'vent_mat.png'))]))
    rows.append(row('RH post foot (mirror)', [('photo (Sheepskin, RH)', fit(S + 'p_ssR.jpg', (300, 0, 1300, 800))), ('r6', fit(R6 + 'footA_R_mat.png')), ('r7d', fit(R7 + 'footA_R_mat.png'))]))
    rows.append(row('LH side wall - heights corrected (sill line, alcove, cup holder, CB panel, light)', [('TMJ Fig. 5 (removed + installed)', fit(S + 'p_tmj.jpg')), ('r6', fit(R6 + 'wall_mat.png')), ('r7d', fit(R7 + 'wall_mat.png'))]))
    rows.append(row('Captain eye view', [('photo (captain side, grey)', fit(S + 'p_capt.jpg')), ('r6', fit(R6 + 'eye_mat.png')), ('r7d', fit(R7 + 'eye_mat.png'))]))
    rows.append(row('Tiller pass', [('TMJ Fig. 5 (1536 px)', fit(S + 'p_tmjTil.jpg')), ('r6 (v5 + drum)', fit(R6 + 'tillerT_mat.png')), ('r7d', fit(R7 + 'tillerT_mat.png'))]))
    rows.append(row('Tiller from the seat', [('photo (UHQ)', fit(S + 'p_uhqTil.jpg')), ('r6', fit(R6 + 'tiller_mat.png')), ('r7d', fit(R7 + 'tiller_mat.png'))]))
    rows.append(row('Console light (7LR) - your sketch: straight top edge, curves in, runs back into the wall; fin tapers down forward',
                    [('TMJ Fig. 5 (1536 px)', fit(S + 'p_tmjFin.jpg')), ('r6 (fin shown lit - cream)', fit(R6 + 'finT_mat.png')), ('r7d (day: lit lens hidden)', fit(R7 + 'finT_mat.png'))]))
    rows.append(row('Console light from below / the side', [('r7d', fit(R7 + 'fin_mat.png')), ('r7d', fit(R7 + 'fin2_mat.png'))]))
    sh = stack(rows, notes, 'DO328JET pillar + window sill remodel, wall heights, tiller, light - review r7d')
    sh.save(out, quality=86); print(out, sh.size)
