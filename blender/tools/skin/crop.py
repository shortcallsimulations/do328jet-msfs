# crop.py img x0 y0 x1 y1 scale out [step]
import sys
from PIL import Image, ImageDraw, ImageFont
f, x0, y0, x1, y1, s, out = sys.argv[1], *map(int, sys.argv[2:6]), float(sys.argv[6]), sys.argv[7]
step = int(sys.argv[8]) if len(sys.argv) > 8 else 20
im = Image.open(f).convert('RGB').crop((x0, y0, x1, y1))
im = im.resize((int((x1-x0)*s), int((y1-y0)*s)), Image.LANCZOS)
d = ImageDraw.Draw(im)
try: fn = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11)
except Exception: fn = None
for x in range((x0//step+1)*step, x1, step):
    X = (x-x0)*s; big = x % (step*5) == 0
    d.line([(X, 0), (X, 8 if not big else 16)], fill=(255, 0, 0)); d.line([(X, im.height-(8 if not big else 16)), (X, im.height)], fill=(255, 0, 0))
    if big: d.text((X+2, 16), str(x), fill=(255, 255, 0), font=fn)
for y in range((y0//step+1)*step, y1, step):
    Y = (y-y0)*s; big = y % (step*5) == 0
    d.line([(0, Y), (8 if not big else 16, Y)], fill=(255, 0, 0)); d.line([(im.width-(8 if not big else 16), Y), (im.width, Y)], fill=(255, 0, 0))
    if big: d.text((18, Y+1), str(y), fill=(255, 255, 0), font=fn)
im.save(out, quality=92)
print(im.size)
