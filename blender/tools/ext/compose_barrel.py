# Compose the exterior-pass step 1 review sheets from tex/fusquad renders (cloud side, PIL).
import sys, os
from PIL import Image, ImageDraw, ImageFont
SRC, OUT = sys.argv[1], sys.argv[2]
try:
    F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22); FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception:
    F = FS = ImageFont.load_default()
def im(n, w):
    p = os.path.join(SRC, n+'.png')
    i = Image.open(p).convert('RGB'); return i.resize((w, round(i.height*w/i.width)), Image.LANCZOS)
def label(img, txt, font=F):
    d = ImageDraw.Draw(img); b = d.textbbox((0, 0), txt, font=font); d.rectangle((0, 0, b[2]+16, b[3]+10), fill=(0, 0, 0))
    d.text((8, 4), txt, fill=(255, 210, 40), font=font)
def sheet(rows, w, gap=6, title=None):
    cols = max(len(r) for r in rows); H = []
    tiles = []
    for r in rows:
        t = [(im(n, w), lab) for n, lab in r]; tiles.append(t); H.append(max(x.height for x, _ in t))
    top = 0
    if title: top = 44
    S = Image.new('RGB', (cols*w+(cols-1)*gap, top+sum(H)+gap*(len(H)-1)), (255, 255, 255))
    if title:
        d = ImageDraw.Draw(S); d.rectangle((0, 0, S.width, top-4), fill=(20, 20, 24)); d.text((10, 8), title, fill=(255, 255, 255), font=F)
    y = top
    for t, h in zip(tiles, H):
        for k, (x, lab) in enumerate(t):
            label(x, lab, FS); S.paste(x, (k*(w+gap), y))
        y += h+gap
    return S
ov = sheet([[('ovL_fwd_now_wire', 'NOW - left side, STA 4.9-10.8'), ('ovL_fwd_new_wire', 'NEW - left side, STA 4.9-10.8')],
            [('ovL_aft_now_wire', 'NOW - left side, STA 10.5-16.4'), ('ovL_aft_new_wire', 'NEW - left side, STA 10.5-16.4')],
            [('ovR_fwd_now_wire', 'NOW - right side, forward'), ('ovR_fwd_new_wire', 'NEW - right side, forward')],
            [('ovR_aft_now_wire', 'NOW - right side, aft'), ('ovR_aft_new_wire', 'NEW - right side, aft')],
            [('ovBot_now_wire', 'NOW - from below, MLG bays'), ('ovBot_new_wire', 'NEW - from below, MLG bays')]], 1000,
           title='Fuselage barrel STA 4.90-16.43: today (boolean cuts) vs clean quads')
ov.save(os.path.join(OUT, 'ext_barrel_overview.jpg'), quality=86)
names = [('door_main', 'main door'), ('door_corner', 'main door corner'), ('win_close', 'window'), ('exit_L', 'left emergency exit'),
         ('exit_R', 'right emergency exit'), ('service_R', 'service door'), ('baggage', 'baggage door'), ('mlg', 'MLG bay (inside the belly fairing)')]
rows = [[(n+'_now_wire', 'NOW - '+t), (n+'_new_wire', 'NEW'), (n+'_now_shade', 'NOW shaded'), (n+'_new_shade', 'NEW shaded')] for n, t in names]
op = sheet(rows, 480, title='Openings: wire and shaded, skin only (doors, glass hidden)')
op.save(os.path.join(OUT, 'ext_barrel_openings.jpg'), quality=86)
cx = sheet([[('ctx_now_ctx', 'NOW - whole aircraft'), ('ctx_new_ctx', 'NEW barrel in place')],
            [('ctxR_now_ctx', 'NOW - right side'), ('ctxR_new_ctx', 'NEW barrel in place')],
            [('mlg_ctx_now_ctx', 'NOW - into the left MLG bay'), ('mlg_ctx_new_ctx', 'NEW')]], 900,
           title='In context (doors closed): nothing should change')
cx.save(os.path.join(OUT, 'ext_barrel_context.jpg'), quality=86)
print('ok', ov.size, op.size, cx.size)
