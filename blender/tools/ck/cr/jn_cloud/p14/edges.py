import numpy as np, json
from PIL import Image
im = np.asarray(Image.open('/home/claude/do328/ns/ph/p14_panel_straight.jpg').convert('RGB')).astype(float)
B = im[:, :, 2]; L = im.mean(2)
# guesses: (name, xl_img, xr_img, top)
G = [('PFD_L', 229, 391, 571), ('MFD_L', 412, 575, 572), ('EICAS', 672, 836, 572), ('MFD_R', 932, 1096, 572), ('PFD_R', 1117, 1280, 572)]
def edge1d(prof, i0, rng, sign):
    """subpixel location of the strongest step (sign +1: dark->bright going +) in prof around i0"""
    a, b = i0-rng, i0+rng
    g = np.convolve(prof, [1, 0, -1], 'same')[a:b] * -1   # g[i] ~ prof[i+1]-prof[i-1]
    g = g*sign; k = int(np.argmax(g)); i = a+k
    if 0 < k < len(g)-1:
        y0, y1, y2 = g[k-1], g[k], g[k+1]; d = 0.5*(y0-y2)/(y0-2*y1+y2) if (y0-2*y1+y2) != 0 else 0
    else: d = 0
    return i+d, g[k]
out = {}
for n, xl, xr, top in G:
    # top edge: columns in the middle 60%, blue panel (bright B) above -> dark bezel below : B goes bright->dark going +y => sign -1
    cols = np.arange(int(xl+0.2*(xr-xl)), int(xr-0.2*(xr-xl)))
    ts = [edge1d(B[:, c], top, 6, -1)[0] for c in cols]
    q = np.polyfit(cols, ts, 1)
    # side edges: rows top+8 .. top+40
    rows = np.arange(top+8, top+45)
    ls = [edge1d(B[r, :], xl, 6, -1)[0] for r in rows]   # left: panel (bright) -> bezel (dark) going +x
    rs = [edge1d(B[r, :], xr, 6, +1)[0] for r in rows]   # right: bezel -> panel going +x
    ql = np.polyfit(rows, ls, 1); qr = np.polyfit(rows, rs, 1)
    # corner = intersection of top line y = q0 x + q1 and side line x = ql0 y + ql1
    def inter(qs):
        # x = a y + b ; y = c x + d -> y = c(a y + b) + d
        a, b = qs; c, d = q; y = (c*b+d)/(1-c*a); return [a*y+b, y]
    out[n] = {'TL': inter(ql), 'TR': inter(qr), 'top_res': float(np.std(np.array(ts)-np.polyval(q, cols))), 'l_res': float(np.std(np.array(ls)-np.polyval(ql, rows))), 'r_res': float(np.std(np.array(rs)-np.polyval(qr, rows)))}
    print(n, ['%.1f' % v for v in out[n]['TL']], ['%.1f' % v for v in out[n]['TR']], 'res %.2f %.2f %.2f' % (out[n]['top_res'], out[n]['l_res'], out[n]['r_res']))
json.dump(out, open('p14/bezel_tops.json', 'w'))
