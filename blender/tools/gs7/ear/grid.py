import sys
from PIL import Image, ImageDraw
k, x0, y0, x1, y1, S, step, out = sys.argv[1], *map(int, sys.argv[2:8]), sys.argv[8]
IMG = {'F': 'gs3/gs_front.jpg', 'U': 'uhq2/uhq_undist_half.jpg'}
im = Image.open(IMG[k]).convert('RGB').crop((x0, y0, x1, y1)); im = im.resize((im.width*S, im.height*S), Image.LANCZOS); d = ImageDraw.Draw(im)
for x in range((x0//step+1)*step, x1, step):
    X = (x-x0)*S; d.line((X, 0, X, im.height), fill=(255, 255, 0) if x % (step*2) == 0 else (0, 255, 255), width=1); d.text((X+2, 2), str(x), fill=(255, 255, 0))
for y in range((y0//step+1)*step, y1, step):
    Y = (y-y0)*S; d.line((0, Y, im.width, Y), fill=(255, 255, 0) if y % (step*2) == 0 else (0, 255, 255), width=1); d.text((2, Y+2), str(y), fill=(255, 255, 0))
im.save(out, quality=92)
