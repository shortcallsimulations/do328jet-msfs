# project the ceiling-pad seam (CeilPad_L/R piping) into the solved photo cameras
import sys, json, numpy as np
sys.path.insert(0, '/home/claude/do328/pm')
from cams import load, photo
from geo import axes
from PIL import Image, ImageDraw
C = load(); J = json.load(open('/mnt/user-data/uploads/do328jet/blender/tools/ck/pm/r15/_ceilpad_piping.json'))
P = np.array(J['CKPT_CeilPad_L']['piping'] + J['CKPT_CeilPad_R']['piping'])
for k in ('uhq', 'hq', 'n821', 'gsf', 'lg'):
    cam = C[k][0]; im = photo(k, C); d = ImageDraw.Draw(im)
    uv = np.array([cam.proj(x) for x in P]).reshape(-1, 2)
    Fw, Rw, Uw = axes(*cam.p[3:6]); dd = P - cam.p[:3]; dep = dd @ np.asarray(Fw)
    xn = (dd @ np.asarray(Rw)) / dep; yn = (dd @ np.asarray(Uw)) / dep; k1 = cam.p[9]
    mono = (1 + 3 * k1 * (xn * xn + yn * yn)) > 0.2
    ok = (dep > 0.05) & mono & (uv[:, 0] > -50) & (uv[:, 0] < cam.W + 50) & (uv[:, 1] > -50) & (uv[:, 1] < cam.H + 50)
    r = max(2, cam.W // 900)
    for u, v in uv[ok]: d.ellipse([u - r, v - r, u + r, v + r], fill=(255, 0, 255))
    ys = uv[ok, 1]; xs = uv[ok, 0]
    print(k, cam.W, cam.H, ok.sum(), (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if ok.any() else None)
    im.save('/tmp/claude-0/r15/pad/%s_pad.jpg' % k, quality=88)
