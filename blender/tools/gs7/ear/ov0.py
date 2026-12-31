import numpy as np, sys
from PIL import Image, ImageDraw
sys.path.insert(0, 'ear'); from cams import *
V7 = dict(ear_top=[(0.503,3.160,2.667),(0.515,3.260,2.682),(0.535,3.340,2.697),(0.560,3.383,2.709),(0.617,3.380,2.723),
                   (0.622,3.378,2.736),(0.650,3.430,2.733),(0.678,3.470,2.728),(0.705,3.495,2.722),(0.740,3.505,2.716)],
          ear_bot=[(0.503,3.160,2.667),(0.562,3.156,2.657),(0.702,3.159,2.633),(0.790,3.172,2.609),(0.850,3.183,2.552),(0.900,3.190,2.480)])
BOX = {'F': (1880, 540, 2576, 860), 'U': (1950, 640, 2910, 1000)}
for k in 'FU':
    im = Image.open(IMG[k]).convert('RGB'); bx = BOX[k]; im = im.crop(bx); S = 2; im = im.resize((im.width*S, im.height*S)); d = ImageDraw.Draw(im)
    for nm, col in (('ear_top', (255, 0, 0)), ('ear_bot', (0, 220, 0))):
        pts = [to_px(k, (-u, y, z)) for u, y, z in V7[nm]]
        pts = [((p[0]-bx[0])*S, (p[1]-bx[1])*S) for p in pts]
        d.line(pts, fill=col, width=3)
        for p in pts: d.ellipse((p[0]-5, p[1]-5, p[0]+5, p[1]+5), outline=col, width=2)
    # grid labels every 50 px native
    for x in range(bx[0]//50*50+50, bx[2], 50):
        X = (x-bx[0])*S; d.line((X, 0, X, 12), fill=(255, 255, 0), width=2); d.text((X+2, 12), str(x), fill=(255, 255, 0))
    for y in range(bx[1]//50*50+50, bx[3], 50):
        Y = (y-bx[1])*S; d.line((0, Y, 12, Y), fill=(255, 255, 0), width=2); d.text((14, Y-6), str(y), fill=(255, 255, 0))
    im.save('/tmp/claude-0/ear/ov0_%s.jpg' % k, quality=90)
