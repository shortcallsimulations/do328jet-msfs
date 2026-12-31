# pair.py <photo> <overlay(scaled)> scale x0 y0 x1 y1 out : photo crop (top) + overlay crop (bottom), both at 'scale', photo-pixel ticks
import sys
from PIL import Image, ImageDraw, ImageFont
ph, ovp = sys.argv[1:3]; s = float(sys.argv[3]); x0, y0, x1, y1 = map(int, sys.argv[4:8]); out = sys.argv[8]
a = Image.open(ph).convert('RGB'); a = a.resize((int(a.width*s), int(a.height*s)), Image.LANCZOS).crop((int(x0*s), int(y0*s), int(x1*s), int(y1*s)))
b = Image.open(ovp).convert('RGB').crop((int(x0*s), int(y0*s), int(x1*s), int(y1*s)))
W, H = a.size; im = Image.new('RGB', (W, 2*H+6), (30, 30, 30)); im.paste(a, (0, 0)); im.paste(b, (0, H+6))
d = ImageDraw.Draw(im); fn = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11)
for x in range((x0//10+1)*10, x1, 10):
    X = (x-x0)*s; L = 14 if x % 50 == 0 else 6
    d.line([(X, 0), (X, L)], fill=(255, 0, 0));
    if x % 50 == 0: d.text((X+2, 12), str(x), fill=(255, 255, 0), font=fn)
for y in range((y0//10+1)*10, y1, 10):
    Y = (y-y0)*s; L = 14 if y % 50 == 0 else 6
    d.line([(0, Y), (L, Y)], fill=(255, 0, 0))
    if y % 50 == 0: d.text((16, Y), str(y), fill=(255, 255, 0), font=fn)
im.save(out, quality=90); print(im.size)
