# Review sheet for skin_layout_v1.json: layout drawn on the p13 unwrap, projected on the p13 / p3 photos, full-length LH schematic.
import sys, json, math, numpy as np
sys.path.insert(0, '/home/claude/do328/ns'); sys.path.insert(0, '/home/claude/do328/skin/sv')
from PIL import Image, ImageDraw, ImageFont
from geo import Cam
import fsurf as F
L = json.load(open('/home/claude/do328/skin/sv/skin_layout_v1.json'))
CUT = json.load(open('/home/claude/do328/skin/sv/_cut_bbox.json'))
FN = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n, b=False): return ImageFont.truetype(FB if b else FN, n)
COL = {'frame': (0, 200, 255), 'frame_est': (120, 160, 200), 'joint': (255, 40, 40), 'lap': (255, 150, 0), 'row': (60, 220, 60),
       'surround': (230, 60, 230), 'feature': (255, 255, 0)}
def th_of(sta, z, side=1):
    y = sta / 1000.0; zc = float(np.interp(y, F.Y, F.ZC))
    best = None
    for t in np.arange(0, 180, 0.2):
        p = F.at(y, t)
        if p is not None and (best is None or abs(p[2] - z) < abs(best[1] - z)): best = (t, p[2])
    return best[0]
def ellipse(cs, ct, hs, ht, n=48): return [[cs + hs * math.cos(a), ct + ht * math.sin(a)] for a in np.linspace(0, 2 * math.pi, n)]
def items():
    """(kind, polyline [(sta, th)], label, dashed)"""
    out = []
    for f in L['frames']:
        if f['sta'] > 18000: continue
        k = 'frame' if f['src'].startswith('drawing') or 'photo' in f['src'] else 'frame_est'
        out.append((k, [[f['sta'], 25], [f['sta'], 178]], f['id'], True))
    for j in L['joints']:
        pts = j.get('pts') or [[j['sta'], j['th'][0]], [j['sta'], j['th'][1]]]
        out.append(('joint', pts, j['id'], False))
    for l in L['laps']:
        pts = l.get('pts') or [[l['sta'][0], l['th']], [l['sta'][1], l['th']]]
        out.append(('lap', pts, l['id'], False))
    for r in L['stringer_rows']:
        if 'pts' in r: out.append(('row', r['pts'], r['id'], True))
        else:
            for t in r['th']: out.append(('row', [[r['sta'][0], t], [r['sta'][1], t]], '', True))
    for k, v in CUT.items():
        if k.startswith('CUTC_Win_L'):
            cy = 0.5 * (v[0][1] + v[1][1]) * 1000; cz = 0.5 * (v[0][2] + v[1][2]); ct = th_of(cy, cz)
            hs = 0.5 * (v[1][1] - v[0][1]) * 1000 + 22; ht = math.degrees((0.5 * (v[1][2] - v[0][2]) + 0.022) / 1.2)
            out.append(('surround', ellipse(cy, ct, hs, ht), '', True))
    for f in L['features']:
        s = f['sta']; t = f['th']
        if isinstance(s, list): pts = [[s[0], t[0]], [s[1], t[0]], [s[1], t[1]], [s[0], t[1]], [s[0], t[0]]]
        else: pts = ellipse(s, t, 45, 2.2, 16)
        out.append(('feature', pts, f['id'].replace('F_', ''), False))
    return out
IT = items()
def skin_pt(sta, th):
    y = sta / 1000.0; i = int(np.clip(np.searchsorted(F.Y, y) - 1, 0, len(F.Y) - 2))
    r, zc = F.r_skin(y, math.radians(th)); return np.array([r * math.sin(math.radians(th)), y, zc + r * math.cos(math.radians(th))])
def densify(pts, step_mm=20.0, step_th=0.5):
    out = []
    for a, b in zip(pts[:-1], pts[1:]):
        n = int(max(abs(b[0] - a[0]) / step_mm, abs(b[1] - a[1]) / step_th, 1))
        for k in range(n): out.append([a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n])
    out.append(pts[-1]); return out
def draw_lines(d, mapf, w=2, labels=True, fs=12, vis=None):
    for kind, pts, lab, dashed in IT:
        P = densify(pts); uv = [mapf(p) for p in P]; col = COL[kind]
        for k in range(len(uv) - 1):
            if uv[k] is None or uv[k + 1] is None: continue
            if dashed and (k // 3) % 2: continue
            d.line([tuple(uv[k]), tuple(uv[k + 1])], fill=col, width=w)
        if labels and lab:
            q = next((u for u in uv if u is not None), None)
            if q is not None: d.text((q[0] + 3, q[1] + 2), lab, fill=col, font=font(fs))
# ---- panel A: p13 unwrap with layout ---------------------------------------------------------------------------------------------
def unwrap_panel(f, s0, s1, t0, t1, sc):
    m = json.load(open(f + '.json')); mm = m['mm']; dth = m['dth']
    px = lambda s: (s / 1000.0 - m['y0']) / (mm / 1000.0); py = lambda t: (t - m['th0']) / dth
    x0, x1, y0, y1 = int(px(s0)), int(px(s1)), int(py(t0)), int(py(t1))
    im = Image.open(f).convert('RGB').crop((x0, y0, x1, y1)); im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
    plain = im.copy(); d = ImageDraw.Draw(im)
    def mp(p):
        if not (s0 <= p[0] <= s1 and t0 <= p[1] <= t1): return None
        return ((px(p[0]) - x0) * sc, (py(p[1]) - y0) * sc)
    draw_lines(d, mp, w=2, fs=13)
    for s in range(int(s0 // 500 + 1) * 500, int(s1), 500):
        X = (px(s) - x0) * sc; d.text((X + 2, 2), 'STA %d' % s, fill=(255, 255, 255), font=font(12))
    for t in range(int(t0 // 20 + 1) * 20, int(t1), 20):
        Y = (py(t) - y0) * sc; d.text((2, Y - 7), '%d deg' % t, fill=(255, 255, 255), font=font(12))
    return plain, im
# ---- panel B: photo with projected layout ------------------------------------------------------------------------------------------
def photo_panel(ph, cj, crop, sc):
    c = json.load(open(cj)); cam = Cam(c['p'], c['W'], c['H']); C = np.array(c['p'][:3])
    im = Image.open(ph).convert('RGB'); d = ImageDraw.Draw(im)
    def mp(p):
        if p[0] < 2050 or p[0] > 18500: return None
        X = skin_pt(p[0], p[1]); zc = X[2] - 1.0 * 0
        n = np.array([math.sin(math.radians(p[1])), 0, math.cos(math.radians(p[1]))])
        if (C - X) @ n <= 0: return None
        u = cam.proj(X[None])[0]
        return (u[0], u[1])
    draw_lines(d, mp, w=1, labels=False)
    im = im.crop(crop); return im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
# ---- panel C: full-length schematic ----------------------------------------------------------------------------------------------
def schematic(W=2400, H=520):
    im = Image.new('RGB', (W, H), (250, 250, 248)); d = ImageDraw.Draw(im)
    s0, s1, t0, t1 = 1500, 22000, 0, 180; mx = lambda s: 60 + (s - s0) / (s1 - s0) * (W - 80); my = lambda t: 40 + (t - t0) / (t1 - t0) * (H - 80)
    d.rectangle([mx(s0), my(0), mx(s1), my(180)], outline=(180, 180, 180))
    zones = [(1500, 2050, 'radome (composite)', (225, 225, 240)), (17976, 20676, 'rear fuselage CFRP - no rivets', (230, 240, 230)),
             (20676, 22000, 'tail cone', (240, 232, 220))]
    for a, b, lab, col in zones:
        d.rectangle([mx(a), my(0), mx(b), my(180)], fill=col); d.text((mx(a) + 4, my(170)), lab, fill=(90, 90, 90), font=font(12))
    d.rectangle([mx(4150), my(0), mx(9577), my(38)], fill=(235, 235, 235)); d.text((mx(4200), my(8)), 'front top fairing FR9-FR23 (geometry)', fill=(110, 110, 110), font=font(11))
    d.rectangle([mx(9978), my(0), mx(17976), my(38)], fill=(235, 235, 235)); d.text((mx(10100), my(8)), 'aft top fairing FR24-FR45 (geometry)', fill=(110, 110, 110), font=font(11))
    d.rectangle([mx(8386), my(128), mx(13188), my(180)], fill=(235, 235, 235)); d.text((mx(8450), my(165)), 'MLG fairing FR20-FR32 (geometry)', fill=(110, 110, 110), font=font(11))
    for k, v in CUT.items():
        if k.startswith(('CUTC_Win_L', 'CUTP_DOOR_Main_L', 'CUTP_DOOR_Baggage_L', 'CUTP_HATCH_TypeIII_L', 'CUTK_SideWin_L', 'CUTK_Windshield_L')):
            ya, yb = v[0][1] * 1000, v[1][1] * 1000; ta, tb = th_of(0.5 * (ya + yb), v[1][2]), th_of(0.5 * (ya + yb), v[0][2])
            d.rectangle([mx(ya), my(ta), mx(yb), my(tb)], outline=(90, 90, 90), fill=(255, 255, 255))
    draw_lines(d, lambda p: (mx(p[0]), my(p[1])), w=1, labels=False)
    for k, s in F.FR.items():
        if k in ('FR1', 'FR7', 'FR10', 'FR15', 'FR22', 'FR35', 'FR45') or k.endswith('0'):
            d.text((mx(s) - 8, 22), k, fill=(0, 120, 170), font=font(10))
    for t in (0, 45, 90, 135, 180): d.text((8, my(t) - 6), '%d' % t, fill=(60, 60, 60), font=font(11))
    d.text((mx(s0), 4), 'LH side, STA 1500 -> 22000 (nose left); vertical = polar angle 0 crown .. 180 keel', fill=(30, 30, 30), font=font(13, True))
    return im
if __name__ == '__main__':
    plain, ann = unwrap_panel('/home/claude/do328/skin/sv/uw13f.jpg', 2060, 9600, 25, 150, 0.42)
    p13 = photo_panel('/home/claude/do328/ns/ph/p13_stripped_side2.jpg', '/home/claude/do328/skin/sv/cam_p13.json', (30, 270, 1600, 800), 1.25)
    p3 = photo_panel('/home/claude/do328/ns/ph/p3_stripped_side.jpg', '/home/claude/do328/skin/sv/cam_p3.json', (50, 350, 1600, 740), 1.29)
    sch = schematic()
    W = 2400; pad = 16; legend_h = 150
    parts = [('A  p13 unwrap (rectified skin, 1.5 mm/px) - photo only', plain.resize((W, int(plain.height * W / plain.width)))),
             ('B  same, with layout v1', ann.resize((W, int(ann.height * W / ann.width)))),
             ('C  layout projected on photo p13 (camera solved)', p13.resize((W, int(p13.height * W / p13.width)))),
             ('D  layout projected on photo p3 (full length, lower resolution)', p3.resize((W, int(p3.height * W / p3.width)))),
             ('E  full-length layout schematic (LH)', sch)]
    H = 70 + sum(p.height + 40 for _, p in parts) + legend_h
    sheet = Image.new('RGB', (W + 2 * pad, H), (24, 24, 28)); d = ImageDraw.Draw(sheet)
    d.text((pad, 14), 'DO328JET fuselage skin layout survey v1 - LH side from the stripped test-article photos (reference only, local)', fill=(255, 255, 255), font=font(26, True))
    y = 70
    for t, p in parts:
        d.text((pad, y), t, fill=(230, 230, 230), font=font(18, True)); y += 30; sheet.paste(p, (pad, y)); y += p.height + 10
    lx = pad; ly = y + 10
    for k, lab in (('joint', 'skin joints (solid)'), ('lap', 'longitudinal laps (solid)'), ('frame', 'frame rivet rows (drawing / photo)'),
                   ('frame_est', 'frame rows, equal-pitch estimate'), ('row', 'stringer / panel rivet rows (photo)'), ('surround', 'window rivet rings (22 mm)'),
                   ('feature', 'small skin features')):
        d.line([(lx, ly + 9), (lx + 40, ly + 9)], fill=COL[k], width=4); d.text((lx + 48, ly), lab, fill=(230, 230, 230), font=font(16)); lx += 340
        if lx > W - 300: lx = pad; ly += 30
    sheet.save('/mnt/user-data/outputs/review/skin_layout_v1_review.jpg', quality=88)
    print(sheet.size)
