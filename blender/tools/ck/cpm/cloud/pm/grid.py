# grid overlay for reading pixel coordinates: python3 grid.py <img> <out> [step] [crop x0,y0,x1,y1] [scale]
import sys
from PIL import Image, ImageDraw, ImageFont
im = Image.open(sys.argv[1]).convert('RGB'); out = sys.argv[2]; st = int(sys.argv[3]) if len(sys.argv) > 3 else 100
if len(sys.argv) > 4 and sys.argv[4] != '-':
    x0, y0, x1, y1 = map(int, sys.argv[4].split(',')); im = im.crop((x0, y0, x1, y1))
else: x0 = y0 = 0
sc = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
d = ImageDraw.Draw(im); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf', 13)
import math
gx = math.ceil(x0 / st) * st
while (gx - x0) * sc < im.width:
    X = (gx - x0) * sc; d.line([(X, 0), (X, im.height)], fill=(255, 255, 0) if gx % (st * 5) else (255, 60, 60), width=1)
    d.text((X + 2, 2), str(gx), font=f, fill=(255, 255, 0)); gx += st
gy = math.ceil(y0 / st) * st
while (gy - y0) * sc < im.height:
    Y = (gy - y0) * sc; d.line([(0, Y), (im.width, Y)], fill=(0, 255, 255) if gy % (st * 5) else (255, 60, 60), width=1)
    d.text((2, Y + 2), str(gy), font=f, fill=(0, 255, 255)); gy += st
im.save(out, quality=90)
