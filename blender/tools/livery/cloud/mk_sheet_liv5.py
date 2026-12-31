# Memphis '98 livery r1 (real UV paint) review sheet - renders of the deployed exterior glTF with the new maps (our model only)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
INTER = '/usr/share/fonts/opentype/inter/'; F = lambda n, s: ImageFont.truetype(INTER + n, s)
BG, INK, MUTE = (24, 27, 33), (238, 240, 244), (160, 168, 180)
def autocrop(im, aspect, margin=0.04):
    a = np.asarray(im).astype(int); bg = a[5, 5]; m = np.abs(a - bg).max(-1) > 12
    ys, xs = np.nonzero(m); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    w, h = (x1 - x0) * (1 + 2 * margin), (y1 - y0) * (1 + 2 * margin); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if w / h < aspect: w = h * aspect
    else: h = w / aspect
    W_, H_ = im.size; w, h = min(w, W_), min(h, H_); cx = min(max(cx, w / 2), W_ - w / 2); cy = min(max(cy, h / 2), H_ - h / 2)
    return im.crop((int(cx - w / 2), int(cy - h / 2), int(cx + w / 2), int(cy + h / 2)))
R = 'view_r1/MEMPHIS_r1_%s.png'
TILES = [('hero_lh', 'Front 3/4, left', (150, 100, 1600, 916)), ('rear_rh', 'Rear 3/4, right', (110, 140, 1510, 928)),
         ('top_rh', 'From above, right', None), ('belly_rh', 'From below, right', None),
         ('nose_lh', 'Nose, left', None), ('nac_lh', 'Left engine', None), ('tail_lh', 'Fin, left', None), ('rear_lh', 'Rear 3/4, left', (380, 140, 1780, 928))]
TW, TH, G = 960, 540, 16
W = 2 * TW + 3 * G; PW = W - 2 * G; PH = int(PW / 3.25); rows = (len(TILES) + 1) // 2
H = 170 + 2 * (PH + 44 + G) + rows * (TH + 44 + G) + 20
s = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(s)
d.text((G + 4, 22), "Memphis '98  -  painted into the real textures", font=F('InterDisplay-Bold.otf', 46), fill=INK)
d.text((G + 4, 86), 'Fuselage, tail and nacelle albedo maps (4096) in the deployed UV layout, rendered from the deployed v1.53 exterior. Confetti is placed on the', font=F('Inter-Regular.otf', 22), fill=MUTE)
d.text((G + 4, 116), 'surface itself (no smear on the belly or nacelles). Kept from the current paint: markings, walkways, gear bays, door insides, inlet duct,', font=F('Inter-Regular.otf', 22), fill=MUTE)
d.text((G + 4, 146), 'horizontal tail + elevators, de-ice boots, wings. Test livery, not deployed; REG is a placeholder.', font=F('Inter-Regular.otf', 22), fill=MUTE)
y = 170
for v, lab in (('side_lh', 'Left profile'), ('side_rh', 'Right profile')):
    d.text((G + 4, y + 6), lab, font=F('InterDisplay-Bold.otf', 26), fill=INK)
    im = autocrop(Image.open(R % v).convert('RGB'), PW / PH, 0.02); s.paste(im.resize((PW, PH), Image.LANCZOS), (G, y + 44)); y += PH + 44 + G
for i, (v, lab, crop) in enumerate(TILES):
    x = G + (i % 2) * (TW + G); yy = y + (i // 2) * (TH + 44 + G)
    d.text((x + 4, yy + 6), lab, font=F('InterDisplay-Bold.otf', 26), fill=INK)
    im = Image.open(R % v).convert('RGB')
    im = im.crop(crop) if crop else im
    s.paste(im.resize((TW, TH), Image.LANCZOS), (x, yy + 44))
s.save('house_livery_memphis_paint_r1.jpg', quality=90); print(s.size)
