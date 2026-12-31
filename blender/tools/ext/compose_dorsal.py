# Compose the exterior-pass step 4c review sheets (top fairing FUS_Dorsal) from tex/quad_dorsal renders (cloud side, PIL).
# python3 compose_dorsal.py <render dir> <out dir>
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
ov = sheet([[('side_now_wire', 'NOW - left side, STA 3.7 - 14.4'), ('side_new_wire', 'NEW - left side')],
            [('top_now_wire', 'NOW - from above (roof hatch left, ECS inlets mid)'), ('top_new_wire', 'NEW - from above')],
            [('q34_now_wire', 'NOW - left front, above'), ('q34_new_wire', 'NEW')],
            [('front_now_wire', 'NOW - front end behind the cockpit'), ('front_new_wire', 'NEW')],
            [('aft_now_wire', 'NOW - aft end over the wing'), ('aft_new_wire', 'NEW')]], 1000,
           title='Top fairing FUS_Dorsal: today (Mirror + Solidify + boolean cuts) vs clean quads - outer skin, wire')
ov.save(os.path.join(OUT, 'ext_dorsal_overview.jpg'), quality=86)
rows = [[('hatch_now_wire', 'NOW - roof hatch'), ('hatch_new_wire', 'NEW'), ('hatch_now_shade', 'NOW shaded (part alone)'),
         ('hatch_new_shade', 'NEW shaded'), ('hatch_now_ctx', 'NOW with the hatch'), ('hatch_new_ctx', 'NEW with the hatch')]]
op = sheet(rows, 420, title='Openings: roof hatch (top + buried bottom) and ECS inlet (left; right is the mirror)')
ecs = sheet([[('ecsC_now_wire', 'NOW - ECS inlet L, from ahead'), ('ecsC_new_wire', 'NEW'), ('ecsC_now_shade', 'NOW shaded'),
              ('ecsC_new_shade', 'NEW shaded'), ('ecsC_now_ctx', 'NOW with the inlet part'), ('ecsC_new_ctx', 'NEW with the inlet part')],
             [('ecsA_now_wire', 'NOW - from behind'), ('ecsA_new_wire', 'NEW'), ('ecsA_now_shade', 'NOW shaded'),
              ('ecsA_new_shade', 'NEW shaded'), ('ecsA_now_ctx', 'NOW with the inlet part'), ('ecsA_new_ctx', 'NEW with the inlet part')]], 420)
S = Image.new('RGB', (op.width, op.height+6+ecs.height), (255, 255, 255)); S.paste(op, (0, 0)); S.paste(ecs, (0, op.height+6))
S.save(os.path.join(OUT, 'ext_dorsal_details.jpg'), quality=86)
cx = sheet([[('q34_now_ctx', 'NOW - in context'), ('q34_new_ctx', 'NEW in place')],
            [('light_now_ctx_r60', 'NOW - light from the front'), ('light_new_ctx_r60', 'NEW')],
            [('light_now_ctx_r150', 'NOW - light from the side'), ('light_new_ctx_r150', 'NEW')],
            [('light_now_ctx_r240', 'NOW - light from behind'), ('light_new_ctx_r240', 'NEW')]], 900,
           title='In context, three light directions: nothing should change (outer skin within 0.84 mm of today)')
cx.save(os.path.join(OUT, 'ext_dorsal_context.jpg'), quality=86)
print('ok', ov.size, S.size, cx.size)
