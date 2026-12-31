import sys, numpy as np
sys.path.insert(0, '/home/claude/do328/pm')
import warpW
from PIL import Image, ImageDraw
warpW.S = '/mnt/user-data/uploads/do328jet/blender/review/pm/b6/'
def pair(box, out, s=0.5, gs=50):
    w = warpW.warp(box, 0.5); p = warpW.photo(box, 0.5)
    sz = (int((box[2]-box[0])*s), int((box[3]-box[1])*s)); w = w.resize(sz, Image.LANCZOS); p = p.resize(sz, Image.LANCZOS)
    W, H = p.size; im = Image.new('RGB', (W, 2*H+6), (255, 255, 255)); im.paste(p, (0, 0)); im.paste(w, (0, H+6))
    d = ImageDraw.Draw(im)
    for k in (0, H+6):
        for x in range((box[0]//gs+1)*gs, box[2], gs):
            X = (x-box[0])*s; d.line([(X, k), (X, k+6)], fill=(255, 0, 0))
            if x % (gs*2) == 0: d.text((X+1, k+7), str(x), fill=(255, 0, 0))
        for y in range((box[1]//gs+1)*gs, box[3], gs):
            Y = (y-box[1])*s+k; d.line([(0, Y), (6, Y)], fill=(255, 0, 0))
            if y % (gs*2) == 0: d.text((8, Y-5), str(y), fill=(255, 0, 0))
    im.save(out, quality=90)
pair((300, 100, 1900, 800), 'cmpL.jpg', 0.8)
pair((3900, 100, 5600, 800), 'cmpR.jpg', 0.75)
