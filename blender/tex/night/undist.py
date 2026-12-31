import json, sys, numpy as np
from PIL import Image
c = json.load(open('cam_night.json')); f, k1 = c['f'], c['k1']
a = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(np.float32); H, W = a.shape[:2]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); ux, uy = (xx-W/2)/f, (yy-H/2)/f; s = 1+k1*(ux*ux+uy*uy)
sx, sy = W/2+f*ux*s, H/2+f*uy*s
x0 = np.clip(np.floor(sx).astype(int), 0, W-2); y0 = np.clip(np.floor(sy).astype(int), 0, H-2); fx = (sx-x0)[..., None]; fy = (sy-y0)[..., None]
o = a[y0, x0]*(1-fx)*(1-fy)+a[y0, x0+1]*fx*(1-fy)+a[y0+1, x0]*(1-fx)*fy+a[y0+1, x0+1]*fx*fy
inside = ((sx >= 0) & (sx < W-1) & (sy >= 0) & (sy < H-1))[..., None]
Image.fromarray(np.clip(o*inside, 0, 255).astype(np.uint8)).save(sys.argv[2], quality=92)
