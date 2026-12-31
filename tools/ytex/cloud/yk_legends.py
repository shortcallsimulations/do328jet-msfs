# YOKE legends: module frame from the yoke's own triangles + the legend raster in the pilot's view plane (u = -x local, v = z local).
# Sizes / places from the cockpit photos' arrangement round the trim module (concept only), cap heights ~2.4 mm.
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'
PX = 2e-5
def frame(Lc, Ln_, mn):
    """Lc / Ln_: per-triangle local centres / normals of one yoke, mn: material names"""
    S = Lc[mn == 'M_YK_Screw']; s2 = np.stack([-S[:, 0], S[:, 2]], 1)
    # two screws: split by the principal direction
    c = s2.mean(0); e = np.linalg.eigh(np.cov((s2 - c).T))[1][:, 1]; k = (s2 - c) @ e > 0; sc = [s2[k].mean(0), s2[~k].mean(0)]
    q_all = np.stack([-Lc[:, 0], Lc[:, 2]], 1)
    mod = (mn == 'M_YK_Black') & (Ln_[:, 1] > 0.6) & (np.linalg.norm(q_all - c, axis=1) < 0.026)
    for s in sc: mod &= np.linalg.norm(q_all - s, axis=1) > 0.0068        # screw bosses out
    blu = Lc[mn == 'M_YK_BtnBlue'].mean(0); rk = Lc[mn == 'M_YK_Rocker'].mean(0)
    mod &= np.linalg.norm(q_all - np.array([-rk[0], rk[2]]), axis=1) > 0.0115    # the IC / XMT knob's bezel out
    mod &= np.linalg.norm(q_all - np.array([-blu[0], blu[2]]), axis=1) > 0.0080  # the AP button's out
    q = q_all[mod]; qc = q.mean(0)
    best = None                                                          # minimum-area rectangle (the module is nearly square: PCA is not)
    for th in np.radians(np.arange(-45, 45, 0.25)):
        a = np.array([np.sin(th), np.cos(th)]); b = np.array([a[1], -a[0]]); pa = (q - qc) @ a; pb = (q - qc) @ b
        lo_a, hi_a = np.percentile(pa, [0.5, 99.5]); lo_b, hi_b = np.percentile(pb, [0.5, 99.5]); ar = (hi_a - lo_a) * (hi_b - lo_b)
        if best is None or ar < best[0]: best = (ar, a, b, lo_a, hi_a, lo_b, hi_b)
    _, a, b, lo_a, hi_a, lo_b, hi_b = best
    MC = qc + 0.5 * (lo_a + hi_a) * a + 0.5 * (lo_b + hi_b) * b; ha = 0.5 * (hi_a - lo_a); hb = 0.5 * (hi_b - lo_b)
    return dict(MC=MC, a=a, b=b, ha=float(ha), hb=float(hb), tilt=float(np.degrees(np.arctan2(a[0], a[1]))), ap=np.array([-blu[0], blu[2]]),
                knob=np.array([-rk[0], rk[2]]), screws=[s.tolist() for s in sc])
def layout(F, left_yoke):
    out = -1.0 if left_yoke else 1.0                     # outboard direction along u (captain's yoke: pilot's left)
    MC, a, b, ha, hb = F['MC'], F['a'], F['b'], F['ha'], F['hb']
    at = lambda p, da, db: p + da * a + db * b
    ctop = at(MC, ha, out * hb); cbot = at(MC, -ha, out * hb)
    items = [('DN', at(ctop, 0.0032, -out * 0.0042), 2.5e-3), ('UP', at(cbot, 0.0030, out * 0.0034), 2.4e-3),
             ('TCS', at(cbot, -0.0088, out * 0.0006), 2.5e-3),
             ('AP', F['ap'] + 0.0083 * a - out * 0.0020 * b, 2.2e-3), ('IC', F['ap'] - 0.0088 * a - out * 0.0058 * b, 2.2e-3),
             ('XMT', F['knob'] - 0.0125 * a + out * 0.0062 * b, 2.2e-3)]
    arrow = (at(cbot, -0.0134, out * 0.0006), -out, 0.0072)
    return items, arrow
def raster(F, left_yoke, path=None):
    items, (ap_, dirn, L_) = layout(F, left_yoke); a, b = F['a'], F['b']
    u0, v0 = F['MC'][0] - 0.05, F['MC'][1] - 0.06; Wd = Hd = int(0.10 / PX)
    img = Image.new('L', (Wd, Hd), 0)
    for txt, pt, h in items:
        f = ImageFont.truetype(FONT, int(h / PX * 1.36)); tw = Image.new('L', (int(h / PX * 5), int(h / PX * 2.4)), 0); dr = ImageDraw.Draw(tw)
        bx = dr.textbbox((0, 0), txt, font=f); dr.text(((tw.width - (bx[2] - bx[0])) / 2 - bx[0], (tw.height - (bx[3] - bx[1])) / 2 - bx[1]), txt, font=f, fill=255)
        tr = tw.rotate(-F['tilt'], resample=Image.BICUBIC, expand=True); cx, cy = (pt[0] - u0) / PX, Hd - (pt[1] - v0) / PX
        img.paste(255, (int(round(cx - tr.width / 2)), int(round(cy - tr.height / 2))), tr)
    hw = 0.00032; p0 = ap_ - dirn * b * L_ / 2; p1 = ap_ + dirn * b * L_ / 2
    toimg = lambda p: ((p[0] - u0) / PX, Hd - (p[1] - v0) / PX)
    dr = ImageDraw.Draw(img); dr.line([toimg(p0), toimg(p1 - dirn * b * 0.0010)], fill=255, width=int(2 * hw / PX))
    dr.polygon([toimg(x) for x in (p1, p1 - dirn * b * 0.0019 + a * 0.0010, p1 - dirn * b * 0.0019 - a * 0.0010)], fill=255)
    img = img.filter(ImageFilter.GaussianBlur(0.8))
    if path: img.save(path)
    return np.asarray(img).astype(np.float32) / 255, u0, v0, Wd, Hd
