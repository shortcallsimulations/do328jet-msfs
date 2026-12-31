# Exterior photo-match audit r1 - review sheet from OUR renders only (no photo pixels): our contour (red) and the photo-measured
# position of the same edge (yellow dots = our contour points moved by the measured offset along the normal), + text.
import json, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
IDS = {int(k): v['o'] for k, v in json.load(open('r2/ids.json')).items()}
F = lambda s, b=False: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if b else ''), s)
def panel(name, box, objs, W=560, ny_max=None, label=''):
    im = cv2.imread('r2/%s_shd.png' % name, cv2.IMREAD_UNCHANGED); a = im[..., 3:4] / 255.0
    rgb = (im[..., :3] * a + np.array([236, 233, 228]) * (1 - a)).astype(np.uint8)
    x0, y0, x1, y1 = box; c = rgb[y0:y1, x0:x1]; s = W / c.shape[1]; c = cv2.resize(c, (W, int(c.shape[0] * s)), interpolation=cv2.INTER_CUBIC)
    P = np.load('priv2/%s_pts.npz' % name); ys, xs, idv, oth, nx, ny, t = (P[k] for k in ('ys', 'xs', 'idv', 'oth', 'nx', 'ny', 't'))
    ks = [k for k, v in IDS.items() if v in objs]; m = np.isin(idv, ks) & (oth == 0) & (xs >= x0) & (xs < x1) & (ys >= y0) & (ys < y1)
    if ny_max is not None: m &= ny < ny_max
    for X, Y in zip(xs[m], ys[m]): cv2.circle(c, (int((X - x0 + 0.5) * s), int((Y - y0 + 0.5) * s)), 2, (40, 40, 220), -1)
    ok = m & ~np.isnan(t)
    for X, Y, NX, NY, T in zip(xs[ok], ys[ok], nx[ok], ny[ok], t[ok]):
        cv2.circle(c, (int((X + NX * T - x0 + 0.5) * s), int((Y + NY * T - y0 + 0.5) * s)), 2, (0, 200, 255), -1)
    img = Image.fromarray(cv2.cvtColor(c, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(img); d.rectangle([0, 0, W - 1, 26], fill=(30, 30, 30)); d.text((8, 4), label, font=F(15, True), fill=(255, 255, 255))
    return img
def bbox_of(name, obj, pad=40):
    P = np.load('priv2/%s_pts.npz' % name); k = [i for i, v in IDS.items() if v == obj][0]; m = P['idv'] == k
    return [int(P['xs'][m].min() - pad), int(P['ys'][m].min() - pad), int(P['xs'][m].max() + pad), int(P['ys'][m].max() + pad)]
TAIL = ('EMP_Fin', 'EMP_Rudder', 'LIGHT_BeaconTop')
p1 = panel('bada', (1480, 150, 1760, 330), TAIL, ny_max=-0.5, label='1  Side (D-BADA camera): fin + rudder top  -0.14 m')
p2 = panel('ls', (1035, 20, 1195, 115), TAIL, ny_max=-0.5, label='1  Side (OE-LJR camera): fin + rudder top  -0.15 m')
p3 = panel('fff', (560, 26, 660, 96), TAIL, ny_max=-0.5, label='1  Front camera: fin cap top  -0.07 to -0.11 m')
ab = bbox_of('tv2', 'WING_Aileron_L', 30)
p4 = panel('tv2', tuple(ab), ('WING_Aileron_L', 'WING_AileronTab_L'), label='2  Top view (parked): LH aileron TE  -0.09 m')
ov = cv2.imread('r2/bada_shd.png', cv2.IMREAD_UNCHANGED); a = ov[..., 3:4] / 255.0
ov = (ov[..., :3] * a + np.array([236, 233, 228]) * (1 - a)).astype(np.uint8)[150:820, 40:1780]; ov = cv2.resize(ov, (1050, int(ov.shape[0] * 1050 / ov.shape[1])), interpolation=cv2.INTER_AREA)
ovi = Image.fromarray(cv2.cvtColor(ov, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(ovi)
sx = 1050 / 1740
def mark(x, y, t, col=(200, 30, 30)):
    X, Y = (x - 40) * sx, (y - 150) * sx; d.ellipse([X - 26, Y - 26, X + 26, Y + 26], outline=col, width=3); d.text((X + 30, Y - 12), t, font=F(18, True), fill=col)
mark(1610, 215, '1'); d.text((10, 8), 'Our render from the refined D-BADA side camera (main v1.99GT)', font=F(16, True), fill=(30, 30, 30))
SW = 1800; sheet = Image.new('RGB', (SW, 1560), (250, 249, 246)); d = ImageDraw.Draw(sheet)
d.text((24, 18), 'DO328JET  -  exterior photo-match audit r1', font=F(30, True), fill=(20, 20, 20))
d.text((24, 60), 'Main v1.99GT (01d68932), read only.  OUR renders only: red = our outline, yellow dots = where the photo puts the same edge (measured offset).', font=F(17), fill=(60, 60, 60))
sheet.paste(ovi, (24, 100)); y = 100
tx = 1095; T = [('Ranked squawks', True, 22, (20, 20, 20)),
 ('1  HIGH  Fin cap + rudder top too tall, about 0.14 m', True, 18, (190, 30, 30)),
 ('   Two side photos (two aircraft) -0.14 / -0.15 m, front -0.07..-0.11 m.', False, 15, (40, 40, 40)),
 ('   HT height/span, bullet, fin LE and dorsal fin match.  Ours: top 0.59 m', False, 15, (40, 40, 40)),
 ('   above the HT top skin; photos about 0.45 m.  Overall height ours 7.28 m', False, 15, (40, 40, 40)),
 ('   (tyre bottom to fin top) vs published 7.24 m - same direction.', False, 15, (40, 40, 40)),
 ('   Fix idea: lower the part above the HT about 0.12 m (fin cap, rudder top,', False, 15, (40, 40, 40)),
 ('   beacon); keep HT, bullet, hinge line.  New candidate, frozen parts untouched.', False, 15, (40, 40, 40)),
 ('2  MEDIUM  Aileron trailing edge about 0.09 m aft of the photos', True, 18, (200, 110, 0)),
 ('   Parked top view both sides -0.09 / -0.10 m; climb-out photos LH -0.11 m', False, 15, (40, 40, 40)),
 ('   (may include deflection); under-wing RH -0.01..-0.03 m.  Check chord', False, 15, (40, 40, 40)),
 ('   against the drawing before any change.', False, 15, (40, 40, 40)),
 ('Checked and matching (within about 1.5-2 px, 20-40 mm)', True, 18, (30, 130, 60)),
 ('   Fuselage side/front/underside outline, nose + radome (side), cockpit and', False, 15, (40, 40, 40)),
 ('   cabin windows, main/service/baggage doors, wing planform, dihedral and', False, 15, (40, 40, 40)),
 ('   span, nacelles + pylons, HT position and span, dorsal fin, belly fairing.', False, 15, (40, 40, 40)),
 ('Not judged', True, 18, (90, 90, 90)),
 ('   Engine close-up (camera solve too weak), wide-angle image corners', False, 15, (40, 40, 40)),
 ('   (lens distortion), gear (retracting / strut compression), flaps in flight.', False, 15, (40, 40, 40)),
 ('   Radome width in the top view (+0.08 m) sits at the lens edge - not trusted.', False, 15, (40, 40, 40))]
for s, b, sz, col in T: d.text((tx, y), s, font=F(sz, b), fill=col); y += sz + 9
y0 = max(110 + ovi.size[1] + 24, y + 10)
# 4 panels in a row, 430 wide each
x = 24; ph = 0
for p in (p1, p2, p3, p4):
    p = p.resize((430, int(p.size[1] * 430 / p.size[0])), Image.LANCZOS); sheet.paste(p, (x, y0)); x += 444; ph = max(ph, p.size[1])
fy = max(y0 + ph, y) + 16
d.text((24, fy), 'Method: 8 solved photo cameras (private photos, cloud only) refined on the airframe silhouette (median residual 1.0-2.9 px); every outline of our render '
       'searched for the matching photo edge along its normal.', font=F(14), fill=(80, 80, 80))
d.text((24, fy + 20), 'Photos stay private in the cloud; the sheet shows only our renders and measured offsets.  Tools: tools\\pa (pa_render.py) + cloud scripts (pa_refine / pa_match / pa_rank).', font=F(14), fill=(80, 80, 80))
sheet = sheet.crop((0, 0, SW, fy + 50))
sheet.save('/mnt/user-data/outputs/pa/photo_audit_r1.jpg', quality=90); print(sheet.size)
