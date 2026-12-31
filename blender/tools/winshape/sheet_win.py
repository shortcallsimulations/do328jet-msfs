import sys, json, numpy as np, cv2
sys.path.insert(0, '/home/claude/do328')
import cockpit_geom as g
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22); FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18); FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
W, H = 1600, 1106
p = np.array(json.load(open('cam_side_A.json'))['p']); rv, tv, f = p[:3], p[3:6], p[6]; K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1.]])
def proj(X):
    pr, _ = cv2.projectPoints(np.asarray(X, float), rv, tv, K, None); return pr.reshape(-1, 2)
def dens(P, step):
    out = []
    for a, b in zip(P, P[1:]+P[:1]):
        n = max(1, int(np.hypot(b[0]-a[0], b[1]-a[1])/step))
        for t in np.arange(n)/n: out.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
    return out
SW2 = proj([(g.skin_x(s, w), s, w) for s, w in dens(list(g.SW), 0.004)])
WS2 = proj([g.ws_pt(x, z) for x, z in dens(list(g.WS), 0.004)])
WR2 = proj([(-x, y, z) for x, y, z in [g.ws_pt(x, z) for x, z in dens(list(g.WS), 0.004)]])
ph = cv2.imread('/root/.claude/uploads/9a9a11ca-cdee-517c-b2bc-673d66746a0b/09faeb0e-image.jpg')
swm = json.load(open('sw_prof.json')); wsm = json.load(open('ws_meas.json'))
def crop(x0, y0, x1, y1, sc, pts=True, lw=2):
    c = cv2.resize(ph[y0:y1, x0:x1], None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)
    for P, col in ((WR2, (255, 140, 0)), (WS2, (255, 0, 255)), (SW2, (0, 0, 255))):
        q = ((P-[x0, y0])*sc).round().astype(int); cv2.polylines(c, [q.reshape(-1, 1, 2)], True, col, lw, cv2.LINE_AA)
    if pts:
        for r in swm:
            qx, qy = r[4]+r[2]*r[6], r[5]+r[2]*r[7]; cv2.circle(c, (int((qx-x0)*sc), int((qy-y0)*sc)), max(2, int(sc*0.6)), (0, 200, 0), -1, cv2.LINE_AA)
        for r in wsm:
            qx, qy = r[6]+r[2]*r[8], r[7]+r[2]*r[9]; cv2.circle(c, (int((qx-x0)*sc), int((qy-y0)*sc)), max(2, int(sc*0.6)), (0, 200, 0), -1, cv2.LINE_AA)
    return Image.fromarray(cv2.cvtColor(c, cv2.COLOR_BGR2RGB))
def lab(img, t):
    d = ImageDraw.Draw(img); b = d.textbbox((0, 0), t, font=FB); d.rectangle((0, 0, b[2]+14, b[3]+10), fill=(0, 0, 0)); d.text((7, 4), t, fill=(255, 210, 40), font=FB); return img
big = lab(crop(190, 335, 670, 500, 3.0), 'Photo with our glass outlines - magenta LH windshield, red LH side window, orange RH windshield; green = bare opening edge found in the photo')
c1 = lab(crop(440, 350, 500, 395, 9.0, lw=2), 'A-post top')
c2 = lab(crop(405, 432, 465, 477, 9.0, lw=2), 'A-post foot')
c3 = lab(crop(572, 343, 627, 388, 9.0, lw=2), 'Side window aft-top')
c4 = lab(crop(600, 452, 650, 492, 10.0, lw=2), 'Side window aft-bottom')
r = cv2.imread('/mnt/user-data/uploads/do328jet/blender/tex/winshape/sideA.png')
x0, y0, x1, y1 = 120, 280, 1000, 760
bl = cv2.addWeighted(ph[y0:y1, x0:x1], 0.5, r[y0:y1, x0:x1], 0.5, 0)
blend = lab(Image.fromarray(cv2.cvtColor(cv2.resize(bl, None, fx=1.6, fy=1.6, interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2RGB)), 'Today\'s model rendered from the solved camera, 50/50 over the photo')
Wd = big.width
def fitw(im, w): return im.resize((w, round(im.height*w/im.width)), Image.LANCZOS)
cw = (Wd-3*8)//4
cs = [fitw(c, cw) for c in (c1, c2, c3, c4)]
blend = fitw(blend, Wd)
import textwrap
txt0 = [
 'Camera solved from features that are NOT the cockpit windows: 4 cabin windows, entry-door edges, radome-joint ring, crown line (rms ~1.5 px, 1 px ~ 5 mm here).',
 'Side window: top edge within 0-4 mm, aft edge 6-10 mm, bottom edge +-8 mm of our glass outline; corner radii match (aft-top r 35, aft-bottom r 30, front corners sharp).',
 'Forward edge (A-post): the bare opening is 2-3 cm aft of our glass edge - our edge lands on the A-post\'s inner rivet line, i.e. on the frame flange the glass covers when it is fitted (the same white flange shows inside every edge of the bare openings). Glazed photos and the earlier 5-photo bundle agree with our glass edge.',
 'Windshield: sill and top edge 0.5-2 cm inside our glass edge (the flange again); outboard edge within ~1 cm at mid height (+-2 cm at the corners - at the limit of this photo).',
 "Verdict: the outlines are right to about 1 cm. Optional: lift the windshield's bottom-outboard corner ~1.5 cm (the photo's sill rises a little more towards the A-post) - at the limit of one photo, so only if you want it. The new quad nose follows the outlines to within 0.5 mm."]
txt = []
for t in txt0: txt += textwrap.wrap(t, 128, subsequent_indent='   ')
th = 30*len(txt)+20
S = Image.new('RGB', (Wd, 50+big.height+8+max(c.height for c in cs)+8+blend.height+8+th), (255, 255, 255))
d = ImageDraw.Draw(S); d.rectangle((0, 0, Wd, 44), fill=(20, 20, 24)); d.text((10, 10), 'Cockpit window shape vs your stripped-fuselage photo (reference only, not packaged)', fill=(255, 255, 255), font=F)
y = 50; S.paste(big, (0, y)); y += big.height+8
for k, c in enumerate(cs): S.paste(c, (k*(cw+8), y))
y += max(c.height for c in cs)+8; S.paste(blend, (0, y)); y += blend.height+8
for t in txt: d.text((12, y), t, fill=(20, 20, 20), font=FS); y += 30
S.save('/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/winshape/v065_window_shape_check.jpg', quality=88)
print(S.size)
