# Compose the exterior-pass step 3 review sheets (aft fuselage + tail cone) from tex/fusquad_aft renders (cloud side, PIL).
# python3 compose_aft.py <render dir> <out dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
SRC, OUT = sys.argv[1], sys.argv[2]
try:
    F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22); FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception:
    F = FS = ImageFont.load_default()
def im(n, w):
    i = Image.open(os.path.join(SRC, n+'.png')).convert('RGB'); return i.resize((w, round(i.height*w/i.width)), Image.LANCZOS)
def label(img, txt, font=FS):
    d = ImageDraw.Draw(img); b = d.textbbox((0, 0), txt, font=font); d.rectangle((0, 0, b[2]+16, b[3]+10), fill=(0, 0, 0))
    d.text((8, 4), txt, fill=(255, 210, 40), font=font)
def sheet(rows, w, gap=6, title=None):
    cols = max(len(r) for r in rows); H = []; tiles = []
    for r in rows:
        t = [(im(n, w), lab) for n, lab in r]; tiles.append(t); H.append(max(x.height for x, _ in t))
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
ov = sheet([[('ovL_now_wire', 'NOW - left side, STA 16.4 - tip'), ('ovL_new_wire', 'NEW - left side')],
            [('ovR_now_wire', 'NOW - right side (APU inlet + port)'), ('ovR_new_wire', 'NEW - right side')],
            [('ovTop_now_wire', 'NOW - from above (APU exhaust at the tip)'), ('ovTop_new_wire', 'NEW - from above')],
            [('ovBot_now_wire', 'NOW - from below'), ('ovBot_new_wire', 'NEW - from below')],
            [('ovL_now_shade', 'NOW - shaded'), ('ovL_new_shade', 'NEW - shaded')]], 1000,
           title='Aft fuselage + tail cone STA 16.43 - tip: today (boolean cuts, 81 lines per side) vs clean quads')
ov.save(os.path.join(OUT, 'ext_aft_overview.jpg'), quality=86)
names = [('apu', 'APU inlet + port (right side)'), ('exh', 'APU exhaust (top, at the tip)'), ('tip', 'tail cone tip')]
rows = [[(n+'_now_wire', 'NOW - '+t), (n+'_new_wire', 'NEW'), (n+'_now_shade', 'NOW shaded'), (n+'_new_shade', 'NEW shaded'),
         (n+'_newN_shade', 'NEW + surface normals')] for n, t in names]
rows.append([('red1_now_wire', 'NOW - joint to the barrel (STA 16.43)'), ('red1_new_wire', 'NEW - first column reduction')])
op = sheet(rows, 400, title='Openings, tip and column reductions: wire and shaded, skin only (APU parts hidden)')
op.save(os.path.join(OUT, 'ext_aft_details.jpg'), quality=86)
cx = sheet([[('ctxRQ_now_ctx', 'NOW - right rear quarter'), ('ctxRQ_new_ctx', 'NEW aft in place')],
            [('ctxLQ_now_ctx', 'NOW - left rear, low'), ('ctxLQ_new_ctx', 'NEW aft in place')],
            [('full_now_ctx', 'NOW - whole aircraft'), ('full_full_ctx', 'NEW - whole quad fuselage (nose + barrel + aft)')],
            [('fullR_now_ctx', 'NOW - from right rear'), ('fullR_full_ctx', 'NEW - whole quad fuselage')]], 900,
           title='In context: nothing should change (differences under 2 mm)')
cx.save(os.path.join(OUT, 'ext_aft_context.jpg'), quality=86)
# shading close-up: the exhaust frame's faint line and the surface-normal option
box = (250, 250, 900, 750); tiles = []
for n, t in (('exh_now_shade', 'NOW'), ('exh_new_shade', 'NEW - faint line along the frame'), ('exh_newN_shade', 'NEW + surface normals')):
    x = Image.open(os.path.join(SRC, n+'.png')).convert('RGB').crop(box); label(x, t); tiles.append(x)
sh = Image.new('RGB', (3*650+12, 44+500), (255, 255, 255)); d = ImageDraw.Draw(sh); d.rectangle((0, 0, sh.width, 40), fill=(20, 20, 24))
d.text((10, 8), 'APU exhaust, shaded close-up: quads vs today\'s exact surface normals', fill=(255, 255, 255), font=F)
for k, x in enumerate(tiles): sh.paste(x, (k*656, 44))
sh.save(os.path.join(OUT, 'ext_aft_shading.jpg'), quality=88)
print('ok', ov.size, op.size, cx.size, sh.size)
