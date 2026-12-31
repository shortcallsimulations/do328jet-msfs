import json, numpy as np, sys
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import map_coordinates
sys.path.insert(0, '/home/claude/do328/pm'); sys.path.insert(0, '/home/claude/do328/ns')
from geo import Cam
from rovl import local_map
import warpW
RV = '/mnt/user-data/uploads/do328jet/blender/review/pm/'
try: F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22); Fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18)
except Exception: F = Fs = ImageFont.load_default()
def warp_any(cam, path, box, s, mx, my):
    up, vp = local_map(cam, s, box); im = np.asarray(Image.open(path).convert('RGB')).astype(float)
    w = np.stack([map_coordinates(im[..., k], [vp + my*s, up + mx*s], order=1, mode='constant', cval=255) for k in range(3)], -1)
    return Image.fromarray(np.clip(w, 0, 255).astype(np.uint8))
def dots(img, pts, box, sc, col=(255, 210, 0)):
    d = ImageDraw.Draw(img)
    for x, y in pts:
        if box[0] <= x <= box[2] and box[1] <= y <= box[3]:
            X, Y = (x-box[0])*sc, (y-box[1])*sc; d.ellipse([X-3, Y-3, X+3, Y+3], fill=col, outline=(0, 0, 0))
    return img
def row(title, ims, labels, width=1800):
    h = max(i.height for i in ims); tw = sum(i.width for i in ims) + 8*(len(ims)-1)
    sc = width/tw; ims = [i.resize((int(i.width*sc), int(i.height*sc)), Image.LANCZOS) for i in ims]
    H = max(i.height for i in ims) + 64; R = Image.new('RGB', (width, H), (255, 255, 255)); d = ImageDraw.Draw(R)
    d.text((8, 4), title, fill=(0, 0, 0), font=F); x = 0
    for i, lb in zip(ims, labels):
        R.paste(i, (x, 34)); d.text((x+6, 38), lb, fill=(255, 255, 255), font=Fs, stroke_width=2, stroke_fill=(0, 0, 0)); x += i.width + 8
    return R
rows = []
# 1. the author's photo (dcp)
DC = json.load(open('cam_dcp_k1fix.json')); cam = Cam(np.array(DC['C'][:10]), 2576, 1717)
gt = {int(k): v for k, v in json.load(open('dcp_glasstop.json')).items() if not (1890 <= int(k) <= 1970)}
P = Image.open('ph/dcp_centre.jpg').convert('RGB'); s = 0.5
for side, box in (('LH', (0, 200, 1000, 520)), ('RH', (1576, 200, 2576, 520))):
    ph = P.crop(box)
    b = warp_any(cam, RV + 'b14_before/dcpW_full_ev.png', box, s, 1000, 700).resize(ph.size, Image.LANCZOS)
    a = warp_any(cam, RV + 'b14/dcpW_full_ev.png', box, s, 1000, 700).resize(ph.size, Image.LANCZOS)
    pts = list(gt.items())
    rows.append(row('Your centre photo, %s windshield top (yellow dots = glass top traced in the photo)' % side,
                    [dots(ph, pts, box, 1), dots(b, pts, box, 1), dots(a, pts, box, 1)], ['photo', 'now (v1.01)', 'r14 tilt']))
# 2. blue straight-on photo
J = json.load(open('jn_cams_p.json'))
pb = {'L': {130: 52, 160: 58, 200: 63, 250: 70, 300: 76, 350: 81, 400: 85, 450: 91}, 'R': {1080: 58, 1050: 63, 1000: 70, 950: 73, 900: 79, 850: 82}}
PB = Image.open(J['blue']['photo']).convert('RGB')
for side, box in (('LH', (90, 0, 600, 160)), ('RH', (620, 0, 1130, 160))):
    sc = 2.0
    ph = PB.crop(box).resize((int((box[2]-box[0])*sc), int((box[3]-box[1])*sc)), Image.LANCZOS)
    b = Image.open(RV + 'b14_before/blueP_full_ev.png').convert('RGB').crop(box).resize(ph.size, Image.LANCZOS)
    a = Image.open(RV + 'b14/blueP_full_ev.png').convert('RGB').crop(box).resize(ph.size, Image.LANCZOS)
    pts = list(pb['L' if side == 'LH' else 'R'].items())
    rows.append(row('Straight-on photo ("blue" cockpit), %s windshield top' % side, [dots(ph, pts, box, sc), dots(b, pts, box, sc), dots(a, pts, box, sc)], ['photo', 'now (v1.01)', 'r14 tilt']))
# 3. UHQ night photo
T = {int(k): v for k, v in json.load(open('photo_target.json'))['top'].items()}
for side, box in (('LH', (300, 150, 1900, 650)), ('RH', (3900, 150, 5600, 650))):
    warpW.S = RV + 'b13/'; b = warpW.warp(box, 0.5); ph = warpW.photo(box, 0.5)
    warpW.S = RV + 'b14/'; a = warpW.warp(box, 0.5)
    pts = list(T.items())
    rows.append(row('High-res night photo (different interior), %s windshield top' % side, [dots(ph, pts, box, 0.5), dots(b, pts, box, 0.5), dots(a, pts, box, 0.5)], ['photo', 'now (v1.01)', 'r14 tilt']))
H = sum(r.height for r in rows) + 10*len(rows); S = Image.new('RGB', (1800, H), (255, 255, 255)); y = 0
for r in rows: S.paste(r, (0, y)); y += r.height + 10
S.save('/mnt/user-data/outputs/pm_audit/5_r14_review.jpg', quality=86); print(S.size)
