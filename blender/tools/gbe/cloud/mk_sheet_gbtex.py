# Review sheet: GEAR_BAYS + ENGINE textures, before (flat glTF materials as exported today) vs after (painted ALBD / COMP), + the two ALBD atlases.
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
SRC, FIN, OUT = sys.argv[1:4]
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
f1, f2, f3 = ImageFont.truetype(FB, 34), ImageFont.truetype(F, 22), ImageFont.truetype(FB, 24)
V = [('mlg_lh', 'MLG left - leg, wheels, well'), ('mlg_wheel', 'MLG wheels + tyres (close)'), ('mlg_strut', 'MLG leg / actuators (close)'),
     ('gear_lh', 'Gear from outboard-forward'), ('mlg_well', 'MLG well from below'), ('nlg_lh', 'NLG'), ('nlg_close', 'NLG wheels (close)'),
     ('fan_lh', 'Fan + inlet (ENGINE)'), ('exhaust_lh', 'Exhaust - heat tint (ENGINE)'), ('core_lh', 'Core, cowls hidden (ENGINE)'),
     ('core_lh_low', 'Core from below, cowls hidden (ENGINE)')]
W, H, PAD, LAB = 900, 506, 16, 40
rows = [v for v in V if os.path.exists(os.path.join(SRC, 'gbtex_%s_after.jpg' % v[0]))]
TH = 900
sh = Image.new('RGB', (2 * W + 3 * PAD, 150 + len(rows) * (H + LAB + PAD) + LAB + TH + 120), (245, 245, 243)); d = ImageDraw.Draw(sh)
d.text((PAD, 18), 'DO328JET - GEAR_BAYS + ENGINE texture sets r1 (Painter)', font=f1, fill=(20, 20, 20))
d.text((PAD, 66), 'Left: today (flat glTF colours). Right: painted 4K ALBD + COMP (AO / roughness / metal). Same EEVEE light, gear down, frame 0.', font=f2, fill=(60, 60, 60))
d.text((PAD, 96), 'Review copy only - main .blend and package untouched. AO shown at 0.6 (MSFS applies it to indirect light only).', font=f2, fill=(60, 60, 60))
y = 150
for vn, lab in rows:
    d.text((PAD, y + 6), lab, font=f3, fill=(20, 20, 20)); y += LAB
    for k, tag in enumerate(('before', 'after')):
        im = Image.open(os.path.join(SRC, 'gbtex_%s_%s.jpg' % (vn, tag))).convert('RGB').resize((W, H), Image.LANCZOS)
        x = PAD + k * (W + PAD); sh.paste(im, (x, y))
        d.rectangle([x, y, x + 120, y + 30], fill=(0, 0, 0) if tag == 'before' else (30, 90, 160)); d.text((x + 8, y + 2), tag.upper(), font=f2, fill=(255, 255, 255))
    y += H + PAD
d.text((PAD, y + 6), 'Texture atlases (ALBD, 4096 px): GEAR_BAYS (left) / ENGINE (right)', font=f3, fill=(20, 20, 20)); y += LAB
for k, p in enumerate(('GBY', 'ENG')):
    im = Image.open(os.path.join(FIN, 'DO328_%s_ALBD.PNG' % p)).convert('RGB').resize((TH, TH), Image.BOX)
    sh.paste(im, (PAD + k * (W + PAD), y))
y += TH + PAD
sh = sh.crop((0, 0, sh.width, y + 10))
sh.save(OUT, quality=86)
print(sh.size)
