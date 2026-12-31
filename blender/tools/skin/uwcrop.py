# uwcrop.py <unwrap.jpg> sta0 sta1 th0 th1 scale out : crop of an unwrap with STA (mm) / polar-angle (deg) ticks
import sys, json
from PIL import Image, ImageDraw, ImageFont
f = sys.argv[1]; s0, s1, t0, t1, sc = map(float, sys.argv[2:7]); out = sys.argv[7]
m = json.load(open(f + '.json')); mm = m['mm']; dth = m['dth']
px = lambda s: (s / 1000.0 - m['y0']) / (mm / 1000.0); py = lambda t: (t - m['th0']) / dth
x0, x1, y0, y1 = int(px(s0)), int(px(s1)), int(py(t0)), int(py(t1))
im = Image.open(f).crop((x0, y0, x1, y1)); im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
d = ImageDraw.Draw(im); fn = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11)
s = int(s0 // 50 + 1) * 50
while s < s1:
    X = (px(s) - x0) * sc; big = s % 250 == 0
    d.line([(X, 0), (X, 12 if big else 5)], fill=(255, 0, 0)); d.line([(X, im.height - (12 if big else 5)), (X, im.height)], fill=(255, 0, 0))
    if big: d.text((X + 2, 10), str(s), fill=(255, 255, 0), font=fn)
    s += 50
t = int(t0 // 2 + 1) * 2
while t < t1:
    Y = (py(t) - y0) * sc; big = t % 10 == 0
    d.line([(0, Y), (12 if big else 5, Y)], fill=(255, 0, 0)); d.line([(im.width - (12 if big else 5), Y), (im.width, Y)], fill=(255, 0, 0))
    if big: d.text((14, Y - 6), str(t), fill=(255, 255, 0), font=fn)
    t += 2
im.save(out, quality=90); print(im.size)
