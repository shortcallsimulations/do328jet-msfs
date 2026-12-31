# Memphis '98 r5 review sheet: titles moved off the wing fairing (renders of our own model only)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
INTER = '/usr/share/fonts/opentype/inter/'; F = lambda n, s: ImageFont.truetype(INTER + n, s)
BG, INK, MUTE = (24, 27, 33), (238, 240, 244), (160, 168, 180)
def autocrop(im, aspect, margin=0.03):
    a = np.asarray(im).astype(int); bg = a[5, 5]; m = np.abs(a - bg).max(-1) > 12
    ys, xs = np.nonzero(m); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    w, h = (x1 - x0) * (1 + 2 * margin), (y1 - y0) * (1 + 2 * margin); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if w / h < aspect: w = h * aspect
    else: h = w / aspect
    W_, H_ = im.size; w, h = min(w, W_), min(h, H_); cx = min(max(cx, w / 2), W_ - w / 2); cy = min(max(cy, h / 2), H_ - h / 2)
    return im.crop((int(cx - w / 2), int(cy - h / 2), int(cx + w / 2), int(cy + h / 2)))
TW, TH, G = 1000, 562, 16
W = 2 * TW + 3 * G; H = 150 + 2 * (TH + 46 + G) + (340 + 46 + G) + 20
s = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(s)
d.text((G + 4, 22), "Memphis '98  r5  -  titles moved off the wing fairing", font=F('InterDisplay-Bold.otf', 44), fill=INK)
d.text((G + 4, 84), 'SHORT CALL now sits on the plain cabin shoulder between the wing-fairing flank (STA 12.4) and the LH baggage door (STA 15.3);', font=F('Inter-Regular.otf', 23), fill=MUTE)
d.text((G + 4, 114), 'about 15 % smaller so it clears both. Everything else unchanged. Concept renders of our model; REG is a placeholder.', font=F('Inter-Regular.otf', 23), fill=MUTE)
y = 150
for v, box, lab in (('rear_rh', (640, 210, 1540, 716), 'Right side, rear 3/4'), ('rear_lh', (380, 210, 1280, 716), 'Left side, rear 3/4')):
    for j, (src, tag) in enumerate((('rend2/MEMPHIS_%s.png' % v, 'BEFORE (r4)'), ('rend5/MEMPHIS2_%s.png' % v, 'AFTER (r5)'))):
        x = G + j * (TW + G)
        d.text((x + 4, y + 6), '%s  -  %s' % (tag, lab), font=F('InterDisplay-Bold.otf', 28), fill=INK if j else MUTE)
        s.paste(Image.open(src).convert('RGB').crop(box).resize((TW, TH), Image.LANCZOS), (x, y + 46))
    y += TH + 46 + G
PH = 340
for j, (v, lab) in enumerate((('side_lh', 'AFTER (r5)  -  left profile'), ('side_rh', 'AFTER (r5)  -  right profile'))):
    x = G + j * (TW + G); d.text((x + 4, y + 6), lab, font=F('InterDisplay-Bold.otf', 28), fill=INK)
    im = autocrop(Image.open('rend5/MEMPHIS2_%s.png' % v).convert('RGB'), TW / PH).resize((TW, PH), Image.LANCZOS)
    s.paste(im, (x, y + 46))
s.save('house_livery_memphis_r5.jpg', quality=90); print(s.size)
