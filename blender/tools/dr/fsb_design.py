# FASTEN SEAT BELT symbol r2 - our own drawing (two hands closing a belt buckle; the author on v1.82: "FSB symbol could be redrawn as the photo's
# two hands + belt").  Simple polygons (no holes) in a unit-height frame: x right, y up, height 1 (the old symbol's height), width ~3.1.
# Writes fsb_r2.json {'polys': [[[x, y], ...], ...]} for the build (each polygon becomes one n-gon, triangulated in Blender) + a preview.
#   python3 fsb_design.py <out.json> <preview.png>
import sys, json, math
from PIL import Image, ImageDraw
OUT, PREV = sys.argv[1:3]
def arc(cx, cy, r, a0, a1, n=8):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def rrect(x0, y0, x1, y1, r, n=5):
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    return (arc(x1 - r, y0 + r, r, -90, 0, n) + arc(x1 - r, y1 - r, r, 0, 90, n) + arc(x0 + r, y1 - r, r, 90, 180, n) + arc(x0 + r, y0 + r, r, 180, 270, n))
def mirror(p): return [(-x, y) for x, y in reversed(p)]
P = []
# belt halves (the left one runs into the tongue plate, the right one is sewn to the buckle frame)
P.append([(-0.98, -0.095), (-0.34, -0.095), (-0.34, 0.095), (-0.98, 0.095)])
P.append([(0.42, -0.095), (0.98, -0.095), (0.98, 0.095), (0.42, 0.095)])
# tongue plate on the left belt end, a small gap before the buckle (the moment of closing)
P.append(rrect(-0.38, -0.17, -0.07, 0.17, 0.04))
# buckle frame as four bars (no hole needed), rounded outer corners, a slot bar inside (the latch)
P.append(rrect(0.02, 0.215, 0.42, 0.30, 0.04)); P.append(rrect(0.02, -0.30, 0.42, -0.215, 0.04))
P.append([(0.02, -0.215), (0.095, -0.215), (0.095, 0.215), (0.02, 0.215)])
P.append([(0.345, -0.215), (0.42, -0.215), (0.42, 0.215), (0.345, 0.215)])
P.append(rrect(0.17, -0.10, 0.225, 0.10, 0.02))
# left hand: sleeve cuff + a gripping fist (knuckles forward, thumb over the belt towards the buckle)
cuff = [(-1.56, -0.25), (-1.43, -0.27), (-1.43, 0.23), (-1.56, 0.25)]
fist = ([(-1.39, -0.22), (-1.13, -0.265)] + arc(-1.0, -0.15, 0.115, 255, 360, 6) + [(-0.885, 0.08)]
        + arc(-0.985, 0.10, 0.10, 10, 75, 4)                              # front knuckle
        + [(-0.90, 0.205)] + arc(-0.80, 0.255, 0.05, -90, 90, 6)          # thumb along the top towards the buckle
        + [(-0.97, 0.305), (-1.10, 0.315), (-1.24, 0.29), (-1.39, 0.215)])
P.append(cuff); P.append(fist)
# finger grooves would be sub-pixel on a 5 mm lit lens - the fist stays one shape
P.append(mirror(cuff)); P.append(mirror(fist))
xs = [x for p in P for x, _ in p]; ys = [y for p in P for _, y in p]
R = {'polys': [[[round(x, 4), round(y, 4)] for x, y in p] for p in P], 'bbox': [min(xs), min(ys), max(xs), max(ys)],
     'note': 'FSB r2: two hands closing a belt buckle (own drawing). Unit height = the old symbol height; centre (0, 0).'}
json.dump(R, open(OUT, 'w'), indent=1)
S = 300; im = Image.new('RGB', (int(3.4 * S), int(1.2 * S)), (28, 28, 30)); d = ImageDraw.Draw(im)
for p in P: d.polygon([(im.size[0] / 2 + x * S, im.size[1] / 2 - y * S) for x, y in p], fill=(255, 160, 40))
im.save(PREV); print('bbox', R['bbox'], 'polys', len(P))
