import json, numpy as np
from PIL import Image, ImageDraw, ImageFont
P = json.load(open('points.json'))
ph = Image.open('wide_photo_undist.jpg').convert('RGB'); gr = Image.open('wide_groups.jpg').convert('RGB')
try:
    F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22); Fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18)
    Ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30)
except Exception:
    F = Fs = Ft = ImageFont.load_default()
LAB = {'F': 'glareshield face end', 'J': 'coaming meets A-post', 'P': 'A-post trim inner edge'}
def panel(side, box, z=2):
    x0, y0, x1, y1 = box; W, H = (x1 - x0) * z, (y1 - y0) * z
    a = ph.crop(box).resize((W, H), Image.LANCZOS); b = gr.crop(box).resize((W, H), Image.LANCZOS)
    da, db = ImageDraw.Draw(a), ImageDraw.Draw(b)
    T = lambda p: ((p[0] - x0) * z, (p[1] - y0) * z)
    for k in 'FJP':
        d = P[side + k]; p = T(d['photo']); m = T(d['model'])
        for dd in (da, db):
            dd.ellipse([p[0] - 9, p[1] - 9, p[0] + 9, p[1] + 9], fill=(255, 40, 40), outline=(255, 255, 255), width=2)
        db.ellipse([m[0] - 13, m[1] - 13, m[0] + 13, m[1] + 13], outline=(255, 255, 255), width=4)
        db.line([p, m], fill=(255, 255, 255), width=3)
        txt = '%s  %s: model %.0f cm further out' % (k, LAB[k], d['d_out_cm'])
        lx = min(max(p[0] - 60, 10), W - 420); ly = p[1] + (22 if k != 'P' else -40)
        for dd in (da, db):
            dd.text((p[0] + 12, p[1] - 30 if k != 'J' else p[1] + 10), k, fill=(255, 255, 255), font=F, stroke_width=3, stroke_fill=(0, 0, 0))
    return a, b
L = panel('L', (120, 760, 620, 1010)); R = panel('R', (1950, 760, 2450, 1010))
Wd = 1000; S = Image.new('RGB', (2 * Wd + 30, 2 * 500 + 330), (24, 26, 30)); d = ImageDraw.Draw(S)
d.text((20, 14), 'DO328JET glareshield end / window-frame transition - the author\'s wide photo vs our v1.23 model (same solved camera)', fill=(255, 255, 255), font=Ft)
d.text((20, 58), 'Top: photo (lens-corrected).  Bottom: photo + model edges - yellow glareshield, orange seal, cyan cockpit lining, blue panel, grey other.  Red dot = photo feature, white ring = same feature on our model.', fill=(210, 210, 210), font=Fs)
S.paste(L[0], (10, 100)); S.paste(L[1], (10, 610)); S.paste(R[0], (Wd + 20, 100)); S.paste(R[1], (Wd + 20, 610))
d.text((20, 1120), 'LH end (captain)', fill=(255, 220, 0), font=F); d.text((Wd + 30, 1120), 'RH end (F/O)', fill=(255, 220, 0), font=F)
y = 1155
for s, X in (('L', 20), ('R', Wd + 30)):
    yy = y
    for k in 'FJP':
        q = P[s + k]
        d.text((X, yy), '%s %-24s model %+.1f cm outboard (photo BL %.3f / model %.3f), %.0f px' % (k, LAB[k], q['d_out_cm'], abs(q['photo_bl']), abs(q['model_bl']), q['dpx']), fill=(230, 230, 230), font=Fs); yy += 26
d.text((20, 1250), 'Camera: solved on this photo from the 5 DU tops, the standby ADI / altimeter and the 10 FGP knobs of the CURRENT model (median 1.5 px).  Offsets in cm: F on the WL 2.905 plane,', fill=(170, 170, 170), font=Fs)
d.text((20, 1276), 'J / P on the STA 3.48 plane.  F (moderate radius) is solid to ~+-2 cm; J / P sit near the photo edge where the lens correction is less certain (+-3 cm).  Photo aircraft = a 328-100 (same airframe).', fill=(170, 170, 170), font=Fs)
S.save('/mnt/user-data/outputs/v124/glareshield_overlay.jpg', quality=90)
# full-frame context
ctx = gr.resize((1288, 858), Image.LANCZOS); ctx.save('/mnt/user-data/outputs/v124/glareshield_overlay_fullframe.jpg', quality=88)
print(S.size)
