import numpy as np, cv2, json, math
from PIL import Image, ImageDraw, ImageFont
G = json.load(open('roofgrid.json')); xs = np.array(G['xs']); ys = np.array(G['ys']); Z = np.array(G['Z'], float)
# clean the recess dips: rows 4.55-4.65 -> rebuild |x|<0.12 from a quadratic fit of the outer columns
for j, y in enumerate(ys):
    m = np.abs(xs) >= 0.12; c = np.polyfit(xs[m], Z[j, m], 2); Z[j, ~m] = np.maximum(Z[j, ~m], np.polyval(c, xs[~m]))
def zr(x, y):
    i = np.clip(np.searchsorted(xs, x)-1, 0, len(xs)-2); j = np.clip(np.searchsorted(ys, y)-1, 0, len(ys)-2)
    tx = (x-xs[i])/(xs[i+1]-xs[i]); ty = (y-ys[j])/(ys[j+1]-ys[j])
    return (Z[j, i]*(1-tx)*(1-ty)+Z[j, i+1]*tx*(1-ty)+Z[j+1, i]*(1-tx)*ty+Z[j+1, i+1]*tx*ty)
def rr(cy, w, l, r, n=8):
    pts = []
    for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        cx_, cy_ = sx*(w/2-r), cy+sy*(l/2-r)
        for k in range(n+1):
            a = math.radians(a0+90*k/n); pts.append((cx_+r*math.cos(a), cy_+r*math.sin(a)))
    return [(x, y, zr(x, y)+0.002) for x, y in pts]
def line_sta(y, n=17): return [(x, y, zr(x, y)+0.002) for x in np.linspace(-0.30, 0.30, n)]
VAR = [('model now  STA 4.27-4.77', 4.520, (255, 40, 40)), ('TMJ: centred between FR10 / FR11  4.42-4.92', 4.669, (0, 200, 255))]
def run(photo, cam, box, scale, out):
    c = json.load(open(cam)); f = c['f']; K = np.array([[f, 0, c['W']/2], [0, f, c['H']/2], [0, 0, 1]]); rv = np.array(c['rv']); tv = np.array(c['tv'])
    def P(pts):
        p, _ = cv2.projectPoints(np.array(pts, float), rv, tv, K, None); p = p.reshape(-1, 2)
        return [((u-box[0])*scale, (v-box[1])*scale) for u, v in p]
    im = Image.open(photo).convert('RGB').crop(box); im = im.resize((im.size[0]*scale, im.size[1]*scale), Image.LANCZOS); d = ImageDraw.Draw(im)
    for nm, y, col in (('FR10 4.488', 4.488, (255, 255, 0)), ('FR11 4.850', 4.850, (255, 160, 0))):
        q = P(line_sta(y)); 
        for k in range(0, len(q)-1, 2): d.line([q[k], q[k+1]], fill=col, width=3)
        d.text((q[-1][0]+4, q[-1][1]-6), nm, fill=col)
    for nm, cy, col in VAR:
        q = P(rr(cy, 0.522, 0.494, 0.05)); d.line(q+[q[0]], fill=col, width=3)
    im.save(out); return im
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18)
U = '/root/.claude/uploads/9a9a11ca-cdee-517c-b2bc-673d66746a0b/'
a = run(U+'ecb76d33-image.webp', 'cam1b.json', (330, 90, 560, 250), 4, 'ov1.png')
b = run(U+'c9b170d9-image.webp', 'cam2.json', (370, 380, 560, 540), 4, 'ov2.png')
