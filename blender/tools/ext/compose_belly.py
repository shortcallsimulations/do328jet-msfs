# Compose the exterior-pass step 4b review sheets (belly / main-gear fairing FUS_BellyFairing) from tex/quad_belly2 renders
# (cloud side, PIL).  python3 compose_belly.py <render dir> <out dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
SRC, OUT = sys.argv[1], sys.argv[2]
try:
    F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22); FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception:
    F = FS = ImageFont.load_default()
def im(n, w, crop=None):
    i = Image.open(os.path.join(SRC, n+'.png')).convert('RGB')
    if crop: i = i.crop(crop)
    return i.resize((w, round(i.height*w/i.width)), Image.LANCZOS)
def label(img, txt, font=FS):
    d = ImageDraw.Draw(img); b = d.textbbox((0, 0), txt, font=font); d.rectangle((0, 0, b[2]+16, b[3]+10), fill=(0, 0, 0))
    d.text((8, 4), txt, fill=(255, 210, 40), font=font)
def sheet(rows, w, gap=6, title=None, crop=None):
    cols = max(len(r) for r in rows); H = []; tiles = []
    for r in rows:
        t = [(im(n, w, crop), lab) for n, lab in r]; tiles.append(t); H.append(max(x.height for x, _ in t))
    top = 44 if title else 0
    S = Image.new('RGB', (cols*w+(cols-1)*gap, top+sum(H)+gap*(len(H)-1)), (255, 255, 255))
    if title:
        d = ImageDraw.Draw(S); d.rectangle((0, 0, S.width, top-4), fill=(20, 20, 24)); d.text((10, 8), title, fill=(255, 255, 255), font=F)
    y = top
    for t, h in zip(tiles, H):
        for k, (x, lab) in enumerate(t):
            label(x, lab); S.paste(x, (k*(w+gap), y))
        y += h+gap
    return S
ov = sheet([[('bot_now_wire', 'NOW - from below (nose right; MLG bays, brake bay, LP air, landing lights)'), ('bot_new_wire', 'NEW - from below')],
            [('sideL_now_wire', 'NOW - left side'), ('sideL_new_wire', 'NEW - left side (hyd. bay A, MLG, landing light)')],
            [('sideR_now_wire', 'NOW - right side'), ('sideR_new_wire', 'NEW - right side (hyd. bay B, O2 bays, LP air)')],
            [('q34_now_wire', 'NOW - left front, below'), ('q34_new_wire', 'NEW')]], 1000,
           title='Belly / main-gear fairing FUS_BellyFairing: today (booleans + bay walls) vs clean quads - wire')
ov.save(os.path.join(OUT, 'ext_belly_overview.jpg'), quality=86)
rows = []
for n, t in (('mlg', 'MLG bay L'), ('bays', 'hyd. bay B + O2 bays (R)'), ('brake', 'brake bay + beacon tab'), ('land', 'landing light L')):
    rows.append([(n+'_now_wire', 'NOW - '+t), (n+'_new_wire', 'NEW'), (n+'_now_shade', 'NOW shaded (part alone)'), (n+'_new_shade', 'NEW shaded'),
                 (n+'_now_ctx', 'NOW in place'), (n+'_new_ctx', 'NEW in place')])
op = sheet(rows, 420, title='Openings: wire, the part alone, and in place with doors / liners / lights (gear down)')
op.save(os.path.join(OUT, 'ext_belly_details.jpg'), quality=86)
cx = sheet([[('q34_now_ctx', 'NOW - in context'), ('q34_new_ctx', 'NEW in place')],
            [('light_now_ctx_r60', 'NOW - light from the front'), ('light_new_ctx_r60', 'NEW')],
            [('light_now_ctx_r150', 'NOW - light from the side'), ('light_new_ctx_r150', 'NEW')],
            [('light_now_ctx_r240', 'NOW - light from behind'), ('light_new_ctx_r240', 'NEW')]], 900,
           title='In context, three light directions: nothing should change (skin within 1.3 mm of today)')
cx.save(os.path.join(OUT, 'ext_belly_context.jpg'), quality=86)
print('ok', ov.size, op.size, cx.size)
