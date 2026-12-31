# review sheet for the dorsal fin v3 proposal (photo crops -> LOCAL ONLY, never committed / packaged)
import cv2, json, numpy as np, sys
from PIL import Image, ImageDraw, ImageFont
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R0 = '/mnt/user-data/uploads/do328jet/blender/tex/tail/v3c/'   # 'now' masks
R1 = '/mnt/user-data/uploads/do328jet/blender/tex/tail/v3e/'   # proposal masks (v3b)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; FONTB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(sz, b=False): return ImageFont.truetype(FONTB if b else FONT, sz)
def outline_on(photo, mask_now, mask_prop, box, sc):
    x0, y0, x1, y1 = box
    img = cv2.imread(photo)[y0:y1, x0:x1]; img = cv2.resize(img, None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)
    Hh, Ww = img.shape[:2]
    for fn, col, th in ((mask_prop, (40, 215, 40), 5), (mask_now, (40, 40, 235), 2)):
        a = np.array(Image.open(fn))[:, :, 3]                          # 2x photo resolution
        a = a[2*y0:2*y1, 2*x0:2*x1]; a = cv2.resize(a, (Ww, Hh), interpolation=cv2.INTER_LINEAR)
        cs, _ = cv2.findContours((a > 127).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        for c in cs:                                                    # skip the stretches lying on the crop border
            c = c.reshape(-1, 2); inside = (c[:, 0] > 2) & (c[:, 0] < Ww-3) & (c[:, 1] > 2) & (c[:, 1] < Hh-3)
            seg = []
            for pt, ok in zip(c, inside):
                if ok: seg.append(pt)
                elif len(seg) > 1: cv2.polylines(img, [np.array(seg, np.int32)], False, col, th, cv2.LINE_AA); seg = []
                else: seg = []
            if len(seg) > 1: cv2.polylines(img, [np.array(seg, np.int32)], False, col, th, cv2.LINE_AA)
    return Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
def profile_chart(fn):
    SCR = "/mnt/user-data/uploads/DO328 Jet/Model/scripts/"
    NS = {}; exec(open(SCR+"tail_geom.py").read(), NS); NS['TG'] = NS
    exec(open(SCR+"emp_mesh.py").read(), NS); exec(open("tools/dorsal_v3_geom.py").read(), NS)
    d = json.load(open('topline_photo.json')); le = json.load(open('le_photo.json'))
    fig, ax = plt.subplots(figsize=(13, 5.2), dpi=100)
    ys = np.arange(11.6, 20.6, 0.01)
    crown = [NS['crown_at'](y) if y > 13.6 else 3.70 for y in ys]
    ax.fill_between(ys, 3.2, crown, color='#d9dde3', lw=0); ax.plot(ys, crown, color='#8a929c', lw=1.2, label='fuselage crown')
    le_z = np.arange(3.4, 6.6, 0.01); ax.plot([NS['fin_le'](z) for z in le_z], le_z, color='#555', lw=1.2, ls='--', label='fin LE line (model = photo above WL 5.5)')
    m = [NS['df_top'](y) for y in ys if y <= 18.4684]; ax.plot([y for y in ys if y <= 18.4684], m, color='#d22', lw=2.4, label='model now (TMJ Flight Controls GA line)')
    p = [NS['df_top3'](y) for y in ys if y <= NS['KINK3'][0]]; ax.plot([y for y in ys if y <= NS['KINK3'][0]], p, color='#1a9a3a', lw=2.4, label='proposal v3 (photo profile)')
    b = np.array([(r[3], r[4]) for r in d['bada'] if 12.4 < r[3] < 19.1 and not 13.6 < r[3] < 13.7])
    l = np.array([(r[3], r[4]) for r in d['ljr'] if 11.7 < r[3] < 18.12])
    ax.plot(b[:, 0], b[:, 1], 'o', ms=3.4, color='#e8a400', label='D-BADA photo (solved camera)')
    ax.plot(l[:, 0], l[:, 1], 's', ms=3.0, color='#6a3fb5', label='OE-LJR photo (solved camera)')
    lb = np.array([(r[1], r[2]) for r in le['bada'] if r[0] >= 4.9]); ax.plot(lb[:, 0], lb[:, 1], 'o', ms=3.4, color='#e8a400')
    ax.plot(*NS['KINK3'], 'D', ms=7, color='#1a9a3a'); ax.annotate('new corner 19.37 / 5.62\n(white boot starts here on D-BADA)', NS['KINK3'], (19.55, 5.05), fontsize=9, arrowprops=dict(arrowstyle='-', color='#1a9a3a'))
    ax.plot(18.4684, 4.4575, 'D', ms=6, color='#d22'); ax.annotate('GA corner 18.47 / 4.46', (18.4684, 4.4575), (18.75, 4.12), fontsize=9, arrowprops=dict(arrowstyle='-', color='#d22'))
    for y in (15.0, 16.0, 17.0, 18.0):
        z0 = NS['df_top'](y); z1 = NS['df_top3'](y)
        ax.annotate('', (y, z1), (y, z0), arrowprops=dict(arrowstyle='<->', color='#333', lw=0.8)); ax.text(y+0.04, (z0+z1)/2, '+%.2f' % (z1-z0), fontsize=9)
    ax.set_xlim(11.6, 20.6); ax.set_ylim(3.3, 6.2); ax.set_aspect('equal'); ax.grid(alpha=0.35)
    ax.set_xlabel('STA (m)'); ax.set_ylabel('WL (m)'); ax.legend(loc='upper left', fontsize=8.5, ncol=2, framealpha=0.95)
    ax.set_title('Dorsal fin top line at BL 0 (LH side photos, pixel rays intersected with the centre plane)', fontsize=11)
    plt.tight_layout(); plt.savefig(fn); plt.close()
def build(out):
    W = 2000
    a = outline_on('bada.jpg', R0+'bada_side_now.png', R1+'bada_side_prop.png', (1080, 60, 1860, 520), 2.0)
    b = outline_on('ljr.jpg', R0+'ljr_side_now.png', R1+'ljr_side_prop.png', (600, 130, 1200, 470), 2.0)
    profile_chart('_profile.png'); c = Image.open('_profile.png')
    def fitw(im, w): return im.resize((w, int(im.height*w/im.width)), Image.LANCZOS)
    a = fitw(a, 1100); b = fitw(b, W-1100-30); c = fitw(c, W-40)
    H = 110 + max(a.height, b.height) + 60 + c.height + 40
    S = Image.new('RGB', (W, H), (250, 250, 250)); D = ImageDraw.Draw(S)
    D.text((20, 14), 'DO328JET tail - dorsal fin vs photos (v0.68 proposal v3b, NOT built into the model)', font=font(30, True), fill=(20, 20, 20))
    D.text((20, 56), 'thin red = model now   thick green = proposal v3   (outlines rendered through each photo\'s solved camera; photos are reference only - local sheet)', font=font(19), fill=(60, 60, 60))
    S.paste(a, (10, 100)); S.paste(b, (10+a.width+20, 100))
    D.text((20, 100+a.height+6), 'D-BADA, camera from 18 cabin points (rms 3.4 px, 1 px ~ 1.2 cm here)', font=font(17), fill=(60, 60, 60))
    D.text((40+a.width, 100+b.height+6), 'OE-LJR, 17 points (rms 2.6 px, 1 px ~ 1.8 cm)', font=font(17), fill=(60, 60, 60))
    y = 100+max(a.height, b.height)+50; S.paste(c, (20, y))
    S.save(out, quality=90); print(out, S.size)
if __name__ == '__main__':
    build(sys.argv[1])
