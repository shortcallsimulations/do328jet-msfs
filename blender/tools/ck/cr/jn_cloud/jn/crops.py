import sys, json, numpy as np
sys.path.insert(0, 'jn'); from cams import *
from PIL import Image, ImageDraw
sys.path.insert(0, '/home/claude/do328/ns'); import geo
side = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in ('L', 'R') else 'L'; sg = 1 if side == 'L' else -1
PTS = np.array([[sg*0.5507, 3.153, 2.8166], [sg*0.70, 3.40, 2.92], np.array(geo.LM['WS%s_OB' % side]), [sg*0.80, 3.30, 2.78], [sg*0.45, 3.40, 2.95]])
def gridcrop(k, box, s, out, marks=()):
    im = Image.open(PHOTO[k]).convert('RGB').crop(box); im = im.resize((int(im.width*s), int(im.height*s)), Image.LANCZOS); d = ImageDraw.Draw(im)
    x0, y0 = box[:2]
    step = 10 if s >= 2 else 20 if s >= 1 else 50
    for x in range((x0//step+1)*step, box[2], step):
        X = (x-x0)*s; big = x % (step*5) == 0; d.line([(X, 0), (X, 14 if big else 6)], fill=(255, 255, 0) if big else (255, 0, 0)); 
        if big: d.text((X+2, 14), str(x), fill=(255, 255, 0), stroke_width=1, stroke_fill=(0, 0, 0))
    for y in range((y0//step+1)*step, box[3], step):
        Y = (y-y0)*s; big = y % (step*5) == 0; d.line([(0, Y), (14 if big else 6, Y)], fill=(255, 255, 0) if big else (255, 0, 0))
        if big: d.text((16, Y-6), str(y), fill=(255, 255, 0), stroke_width=1, stroke_fill=(0, 0, 0))
    for (u, v, c) in marks:
        X, Y = (u-x0)*s, (v-y0)*s; d.ellipse([X-4, Y-4, X+4, Y+4], outline=c, width=2)
    im.save(out)
if __name__ == '__main__':
    for k in CAMS:
        uv = proj(k, PTS); c = CAMS[k]
        lo = uv.min(0); hi = uv.max(0); m = 0.35*(hi-lo).max()
        box = [int(max(0, lo[0]-m)), int(max(0, lo[1]-m)), int(min(c['W'], hi[0]+m)), int(min(c['H'], hi[1]+m))]
        s = 1000/(box[2]-box[0])
        print(k, box, round(s, 2), np.round(uv).astype(int).tolist())
        gridcrop(k, box, s, 'jn/c_%s_%s.png' % (k, side), [(u, v, (0, 255, 0)) for u, v in uv])
