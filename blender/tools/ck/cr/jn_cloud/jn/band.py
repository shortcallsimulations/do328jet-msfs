import sys, json, numpy as np
sys.path.insert(0, 'jn'); from cams import PHOTO, CAMS
from PIL import Image
from scipy.ndimage import uniform_filter1d
SCALE = {'blue': 1, 'capt': 2, 'uhq': 0.5, 'lg': 0.5, 'gsf': 0.5, 'p14': 1}
def load(k, tag):
    ph = np.asarray(Image.open(PHOTO[k]).convert('RGB')).astype(float)
    rn = '/mnt/user-data/uploads/do328jet/blender/review/cr/%s_%s_mat.png' % ('p14_lift' if k == 'p14' and tag == 'jn0' else k, tag) if not (k == 'p14' and tag == 'jn0') else '/mnt/user-data/uploads/do328jet/blender/review/cr/p14_lift_mat.png'
    r = Image.open(rn).convert('RGB').resize((CAMS[k]['W'], CAMS[k]['H']), Image.LANCZOS)
    return ph, np.asarray(r).astype(float)
def trace(img, xs, y0f, y1f, dark=55, sm=3):
    """per column x: scan y from y0f(x) to y1f(x); first run of 'dark' (max channel < dark) pixels -> (top, bottom)"""
    out = []
    for x in xs:
        a, b = int(y0f(x)), int(y1f(x)); col = img[a:b, int(x), :].max(1)
        col = uniform_filter1d(col, sm)
        d = np.where(col < dark)[0]
        if len(d) == 0: out.append((np.nan, np.nan)); continue
        t = d[0]; k = t
        while k+1 < len(col) and col[k+1] < dark: k += 1
        out.append((a+t, a+k+1))
    return np.array(out, float)
if __name__ == '__main__':
    k = sys.argv[1]; tag = sys.argv[2]; xs = np.arange(*[int(v) for v in sys.argv[3].split(',')])
    p0, p1, q0, q1 = [float(v) for v in sys.argv[4].split(',')]          # y window lines: y0 = p0 + (x-xs0)*slope...
    y0f = lambda x: p0+(x-xs[0])*(p1-p0)/(xs[-1]-xs[0]); y1f = lambda x: q0+(x-xs[0])*(q1-q0)/(xs[-1]-xs[0])
    ph, r = load(k, tag)
    dk = int(sys.argv[5]) if len(sys.argv) > 5 else 55
    A = trace(ph, xs, y0f, y1f, dk); B = trace(r, xs, y0f, y1f, dk)
    for x, a, b in zip(xs[::max(1, len(xs)//20)], A[::max(1, len(xs)//20)], B[::max(1, len(xs)//20)]):
        print('x %5d  photo %6.1f-%6.1f (%5.1f)   model %6.1f-%6.1f (%5.1f)' % (x, a[0], a[1], a[1]-a[0], b[0], b[1], b[1]-b[0]))
    json.dump({'x': xs.tolist(), 'photo': A.tolist(), 'model': B.tolist()}, open('jn/band_%s_%s.json' % (k, tag), 'w'))
