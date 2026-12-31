import numpy as np, json
from PIL import Image, ImageDraw
im0 = Image.open('/home/claude/do328/ns/ph/p14_panel_straight.jpg').convert('RGB')
im = np.asarray(im0).astype(float); B = im[:, :, 2]
G = [('PFD_L', 229, 391, 571), ('MFD_L', 412, 575, 572), ('EICAS', 672, 836, 572), ('MFD_R', 932, 1096, 572), ('PFD_R', 1117, 1280, 572)]
def edge1d(prof, i0, rng, sign):
    a, b = i0-rng, i0+rng+1
    g = (prof[a+1:b+1]-prof[a-1:b-1])*sign; k = int(np.argmax(g)); i = a+k
    if 0 < k < len(g)-1:
        y0, y1, y2 = g[k-1], g[k], g[k+1]; den = (y0-2*y1+y2); d = 0.5*(y0-y2)/den if den != 0 else 0
    else: d = 0
    return i+d, g[k]
def robust_line(t, s):
    t = np.array(t, float); s = np.array(s, float); keep = np.ones(len(t), bool)
    for _ in range(4):
        q = np.polyfit(t[keep], s[keep], 1); r = s-np.polyval(q, t); sd = 1.4826*np.median(np.abs(r[keep]-np.median(r[keep])))+0.15
        keep = np.abs(r) < 2.5*sd
    return q, float(np.std(r[keep])), int(keep.sum())
out = {}; dr = ImageDraw.Draw(im0)
for n, xl, xr, top in G:
    cols = np.arange(int(xl+0.1*(xr-xl)), int(xr-0.1*(xr-xl)))
    ts = [edge1d(B[:, c], top, 5, -1)[0] for c in cols]; q, rt, kt = robust_line(cols, ts)
    rows = np.arange(top+6, top+40)
    ls = [edge1d(B[r, :], xl, 5, -1)[0] for r in rows]; ql, rl, kl = robust_line(rows, ls)
    rs = [edge1d(B[r, :], xr, 5, +1)[0] for r in rows]; qr, rr, kr = robust_line(rows, rs)
    def inter(qs):
        a, b = qs; c, d = q; y = (c*b+d)/(1-c*a); return [float(a*y+b), float(y)]
    out[n] = {'TL': inter(ql), 'TR': inter(qr), 'res': [rt, rl, rr], 'keep': [kt, kl, kr]}
    print(n, ['%.1f' % v for v in out[n]['TL']], ['%.1f' % v for v in out[n]['TR']], 'res %.2f %.2f %.2f keep %d/%d %d/%d %d/%d' % (rt, rl, rr, kt, len(cols), kl, len(rows), kr, len(rows)))
    for P in (out[n]['TL'], out[n]['TR']): dr.ellipse([P[0]-2, P[1]-2, P[0]+2, P[1]+2], outline=(255, 0, 0))
    dr.line([(cols[0], np.polyval(q, cols[0])), (cols[-1], np.polyval(q, cols[-1]))], fill=(0, 255, 0))
json.dump(out, open('p14/bezel_tops.json', 'w'))
c = im0.crop((200, 540, 1310, 620)); c = c.resize((c.width*2, c.height*2)); c.save('p14/chk_tops.png')
