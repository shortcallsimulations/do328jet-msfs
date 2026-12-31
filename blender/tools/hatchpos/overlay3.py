import numpy as np, cv2, json, math
from PIL import Image, ImageDraw, ImageFont
exec(open('overlay.py').read().split("def run(")[0])
def zr2(x, y): return zr(x, y) if y <= 5.09 else zr(x, 5.09)+(y-5.09)*0.13
def win(cy, cx, w, l, C):
    pts = []
    for (su, sv, a0), (ru, rv_) in zip(((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)), C):
        cu, cv = su*(w/2-ru), sv*(l/2-rv_); n = 10
        for k in range(n+1):
            a = math.radians(a0+90*k/n); pts.append((cx+cu+ru*math.cos(a), cy+cv+rv_*math.sin(a)))
    return [(x, y, zr2(x, y)) for x, y in pts]
CORN = [(0.015, 0.015), (0.125, 0.110), (0.012, 0.012), (0.005, 0.005)]
CORN2 = [(0.015, 0.015), (0.140, 0.150), (0.012, 0.012), (0.005, 0.005)]
def ell(cy, a=0.12, b=0.10): return [(a*math.cos(t), cy+b*math.sin(t), zr2(a*math.cos(t), cy+b*math.sin(t))+0.03) for t in np.linspace(0, 2*math.pi, 48)]
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
def run(photo, cam, box, scale, out):
    c = json.load(open(cam)); f = c['f']; K = np.array([[f, 0, c['W']/2], [0, f, c['H']/2], [0, 0, 1]]); rv = np.array(c['rv']); tv = np.array(c['tv'])
    def P(pts):
        p, _ = cv2.projectPoints(np.array(pts, float), rv, tv, K, None); p = p.reshape(-1, 2)
        return [((u-box[0])*scale, (v-box[1])*scale) for u, v in p]
    im = Image.open(photo).convert('RGB').crop(box); im = im.resize((im.size[0]*scale, im.size[1]*scale), Image.LANCZOS); d = ImageDraw.Draw(im)
    RED, GRN = (255, 40, 40), (30, 210, 60)
    q = P(rr(4.520, 0.522, 0.494, 0.05)); d.line(q+[q[0]], fill=RED, width=3)
    q = P(win(4.580, 0.0, 0.190, 0.150, CORN)); d.line(q+[q[0]], fill=RED, width=2)
    q = P(ell(4.98)); d.line(q+[q[0]], fill=RED, width=3)
    q = P(rr(4.575, 0.522, 0.494, 0.05)); d.line(q+[q[0]], fill=GRN, width=3)
    q = P(win(4.6325, -0.04, 0.190, 0.205, CORN2)); d.line(q+[q[0]], fill=GRN, width=2)
    q = P(ell(5.27)); d.line(q+[q[0]], fill=GRN, width=3)
    im.save(out); return im
U = '/root/.claude/uploads/9a9a11ca-cdee-517c-b2bc-673d66746a0b/'
a = run(U+'ecb76d33-image.webp', 'cam1b.json', (340, 100, 590, 230), 4, 'ov1c.png')
b = run(U+'c9b170d9-image.webp', 'cam2.json', (385, 335, 560, 530), 4, 'ov2c.png')
