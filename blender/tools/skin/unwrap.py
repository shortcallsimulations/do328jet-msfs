# unwrap.py <photo> <cam.json> <out.png> y0 y1 [th0 th1] [mm_per_px] : rectified skin map of the LH side seen in a photo
#   x = STA (mm), y = polar angle (deg; 0 = crown, 90 = LH side at the section centre, 180 = keel); frame stations + WL ticks drawn
import sys, json, math, numpy as np; sys.path.insert(0, '/home/claude/do328/ns'); sys.path.insert(0, '/home/claude/do328/skin/sv')
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import map_coordinates
from geo import Cam
import fsurf as F
ph, cj, out = sys.argv[1:4]; y0, y1 = float(sys.argv[4]), float(sys.argv[5])
th0 = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0; th1 = float(sys.argv[7]) if len(sys.argv) > 7 else 180.0
mm = float(sys.argv[8]) if len(sys.argv) > 8 else 2.0
c = json.load(open(cj)); cam = Cam(c['p'], c['W'], c['H']); C = np.array(c['p'][:3])
ys = np.arange(y0, y1, mm / 1000.0); dth = math.degrees(mm / 1000.0 / 1.2); ths = np.arange(th0, th1, dth)
YY, TT = np.meshgrid(ys, np.radians(ths))
# vectorised skin radius
i = np.clip(np.searchsorted(F.Y, YY) - 1, 0, len(F.Y) - 2); t = (YY - F.Y[i]) / (F.Y[i + 1] - F.Y[i])
f = (TT + math.pi) / (2 * math.pi) * F.NB - 0.5; j0 = np.floor(f).astype(int) % F.NB; j1 = (j0 + 1) % F.NB; u = f - np.floor(f)
RR = np.hypot(F.X, F.Z - F.ZC[:, None])
r = (RR[i, j0] * (1 - u) + RR[i, j1] * u) * (1 - t) + (RR[i + 1, j0] * (1 - u) + RR[i + 1, j1] * u) * t
zc = F.ZC[i] * (1 - t) + F.ZC[i + 1] * t
P = np.stack([r * np.sin(TT), YY, zc + r * np.cos(TT)], -1)
n = np.stack([np.sin(TT), np.zeros_like(TT), np.cos(TT)], -1)
fac = ((C - P) * n).sum(-1) / np.linalg.norm(C - P, axis=-1)
uv = cam.proj(P.reshape(-1, 3)).reshape(P.shape[0], P.shape[1], 2)
img = np.asarray(Image.open(ph).convert('RGB')).astype(float)
ok = (fac > 0.08) & ~np.isnan(r) & (uv[..., 0] >= 0) & (uv[..., 0] < c['W'] - 1) & (uv[..., 1] >= 0) & (uv[..., 1] < c['H'] - 1)
outi = np.zeros(P.shape[:2] + (3,))
for k in range(3): outi[..., k] = map_coordinates(img[..., k], [uv[..., 1], uv[..., 0]], order=1, mode='nearest')
outi[~ok] = 40
im = Image.fromarray(outi.astype(np.uint8)); d = ImageDraw.Draw(im)
fn = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 12)
H = im.height
for k, s in F.FR.items():
    if not (y0 * 1000 <= s <= y1 * 1000): continue
    X = (s / 1000.0 - y0) / (mm / 1000.0); d.line([(X, 0), (X, 10)], fill=(0, 255, 255)); d.line([(X, H - 10), (X, H)], fill=(0, 255, 255))
    d.text((X + 2, 2), k, fill=(0, 255, 255), font=fn)
for th in range(int(th0 // 10 * 10), int(th1) + 1, 10):
    Yp = (th - th0) / dth
    if 0 <= Yp < H: d.line([(0, Yp), (10, Yp)], fill=(255, 220, 0)); d.text((12, Yp - 7), '%d' % th, fill=(255, 220, 0), font=fn)
im.save(out, quality=90)
json.dump({'y0': y0, 'y1': y1, 'th0': th0, 'th1': th1, 'mm': mm, 'dth': dth, 'W': im.width, 'H': im.height}, open(out + '.json', 'w'))
print(out, im.size, 'dth %.4f' % dth)
