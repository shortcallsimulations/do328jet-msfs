import sys
from PIL import Image
out = sys.argv[1]; fs = sys.argv[2:]; RD = '/mnt/user-data/uploads/do328jet/blender/'
ims = [Image.open(RD+f).convert('RGB') for f in fs]
W = 1400; cols = 2 if len(ims) > 1 else 1; w = W//cols
ims = [im.resize((w, int(im.height*w/im.width))) for im in ims]
rows = [ims[i:i+cols] for i in range(0, len(ims), cols)]; H = sum(max(i.height for i in r) for r in rows)
T = Image.new('RGB', (W, H), 'white'); y = 0
for r in rows:
    for j, im in enumerate(r): T.paste(im, (j*w, y))
    y += max(i.height for i in r)
T.save(out, quality=88)
