import sys, json
sys.path.insert(0, '/home/claude/do328/pm'); sys.path.insert(0, '/home/claude/do328/ns')
from cams import load, photo
from PIL import Image, ImageDraw
# usage: crop.py cam x0 y0 x1 y1 out scale [gridstep]
n, x0, y0, x1, y1, out, sc = sys.argv[1], *map(int, sys.argv[2:6]), sys.argv[6], float(sys.argv[7])
gs = int(sys.argv[8]) if len(sys.argv) > 8 else 50
im = photo(n).crop((x0, y0, x1, y1)); im = im.resize((int((x1-x0)*sc), int((y1-y0)*sc)), Image.LANCZOS)
d = ImageDraw.Draw(im)
for x in range((x0//gs+1)*gs, x1, gs):
    X = (x-x0)*sc; d.line([(X, 0), (X, 8)], fill=(255, 0, 0)); d.text((X+1, 9), str(x), fill=(255, 0, 0)) if x % (gs*2) == 0 else None
for y in range((y0//gs+1)*gs, y1, gs):
    Y = (y-y0)*sc; d.line([(0, Y), (8, Y)], fill=(255, 0, 0)); d.text((9, Y-5), str(y), fill=(255, 0, 0)) if y % (gs*2) == 0 else None
im.save(out, quality=92)
