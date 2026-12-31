import cv2, numpy as np, textwrap
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22); FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17); FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18)
D = '/mnt/user-data/uploads/DO328 Jet/'
# (label, file, crop, glass line (p0,p1), hatch top y, hatch bottom y, hatch centre x)
P = [('D-BCAS 328JET (door external power and document latch.jpg)', D+'door external power and document latch.jpg', (360, 175, 500, 320), ((383, 241), (490, 262)), 268, 295, 421.5),
     ('SUN-AIR 328JET (Door open.jpg)', D+'Door open.jpg', (350, 195, 570, 390), ((380, 292), (555, 312)), 322, 361, 399.5),
     ('Hainan 328JET (front iso.jpg)', D+'front iso.jpg', (430, 180, 600, 345), ((447, 266), (565, 287)), 299, 333, 498),
     ('Cirrus 328-100 turboprop (GPU door.jpg)', D+'GPU door.jpg', (450, 215, 630, 360), ((475, 288), (610, 312)), 313, 346, 502),
     ('Your stripped fuselage (bare opening)', '/root/.claude/uploads/9a9a11ca-cdee-517c-b2bc-673d66746a0b/09faeb0e-image.jpg', (420, 430, 560, 565), ((445, 457), (630, 479)), 490, 530, 480),
     ('OUR MODEL today (same camera as the stripped photo)', '/mnt/user-data/uploads/do328jet/blender/tex/fusquad/nose_v22/pSideA_now_ctx.png', (420, 430, 560, 565), ((452.1, 455.9), (542.1, 467.1)), 507.2, 547.8, 473.8)]
tiles = []
for lab, fn, (x0, y0, x1, y1), (a, b), ht, hb, hx in P:
    im = cv2.imread(fn); c = im[y0:y1, x0:x1].copy(); sc = 420.0/(x1-x0); c = cv2.resize(c, None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)
    gy = a[1]+(hx-a[0])*(b[1]-a[1])/(b[0]-a[0]); gap = ht-gy; dia = hb-ht; r = gap/dia
    T = lambda x, y: (int((x-x0)*sc), int((y-y0)*sc))
    cv2.line(c, T(a[0], a[1]), T(b[0], b[1]), (255, 0, 255), 2, cv2.LINE_AA)
    for yy, col in ((ht, (0, 200, 0)), (hb, (0, 200, 0))): cv2.line(c, T(hx-30, yy), T(hx+30, yy), col, 2, cv2.LINE_AA)
    cv2.line(c, T(hx+24, gy), T(hx+24, ht), (0, 140, 255), 3, cv2.LINE_AA)
    t = Image.fromarray(cv2.cvtColor(c, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(t)
    d.rectangle((0, 0, t.width, 24), fill=(0, 0, 0)); d.text((5, 3), lab[:44], fill=(255, 210, 40), font=FB)
    d.rectangle((0, t.height-28, t.width, t.height), fill=(0, 0, 0)); d.text((5, t.height-25), 'gap / hatch dia = %.2f  ->  ~%d mm' % (r, round(r*180)), fill='white', font=FB)
    tiles.append(t); print(lab, round(r, 3))
W = 420; th = max(t.height for t in tiles)
txt0 = ["Magenta = window glass bottom edge, green = hatch top / bottom, orange = the gap. The gap is measured in hatch diameters right beside the hatch, so it hardly depends on the camera angle.",
        "All five (four airframes, JET and turboprop) put the hatch top 0.61-0.72 hatch diameters under the window glass (11-13 cm). Our model: 1.20 in the same view (24 cm along the skin).",
        "Proposed: hatch centre WL 2.551 -> ~2.645 (+9 cm) and STA 3.628 -> 3.66 (+3 cm, from the stripped-photo camera). The cockpit alcove / inner door / latch built round it move with it (comparison before any change)."]
txt = []
for t0 in txt0: txt += textwrap.wrap(t0, 118)
S = Image.new('RGB', (3*(W+6), 50+2*(th+6)+30*len(txt)+20), 'white'); d = ImageDraw.Draw(S)
d.rectangle((0, 0, S.width, 44), fill=(20, 20, 24)); d.text((10, 10), 'Document hatch height in your reference photos (reference only)', fill='white', font=F)
for k, t in enumerate(tiles): S.paste(t, ((k % 3)*(W+6), 50+(k//3)*(th+6)))
y = 50+2*(th+6)+8
for t0 in txt: d.text((10, y), t0, fill=(20, 20, 20), font=FS); y += 30
S.save('v065_dochatch_refphotos.jpg', quality=88); print(S.size)
