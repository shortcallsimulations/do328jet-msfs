# Compose the go-live preview sheets (whole quad fuselage vs today) from tex/golive renders (cloud side, PIL).
# python3 compose_golive.py <render dir> <out dir>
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
ov = sheet([[('sideL_now_wire', 'TODAY - fuselage + top + belly fairing, left side'), ('sideL_live_wire', 'GO-LIVE - quad fuselage + quad fairings')],
            [('top_now_wire', 'TODAY - from above'), ('top_live_wire', 'GO-LIVE')],
            [('bottom_now_wire', 'TODAY - from below'), ('bottom_live_wire', 'GO-LIVE')]], 1100,
           title='Go-live preview: the whole fuselage today (booleans) vs all clean quads - wire')
ov.save(os.path.join(OUT, 'golive_overview.jpg'), quality=85)
cx = sheet([[('sideL_now_ctx', 'TODAY - left side'), ('sideL_live_ctx', 'GO-LIVE')],
            [('top_now_ctx', 'TODAY - from above'), ('top_live_ctx', 'GO-LIVE')],
            [('bottom_now_ctx', 'TODAY - from below (gear down)'), ('bottom_live_ctx', 'GO-LIVE')],
            [('qfront_now_ctx', 'TODAY - left front'), ('qfront_live_ctx', 'GO-LIVE')],
            [('qrear_now_ctx', 'TODAY - right rear'), ('qrear_live_ctx', 'GO-LIVE')],
            [('low_now_ctx', 'TODAY - left, below'), ('low_live_ctx', 'GO-LIVE')]], 1000,
           title='Go-live preview: whole aircraft as it renders - nothing should change')
cx.save(os.path.join(OUT, 'golive_context.jpg'), quality=85)
dt = sheet([[('seam_now_wire', 'TODAY - STA 16.43 (barrel / aft joint)'), ('seam_live_wire', 'GO-LIVE - joined, no seam'), ('seam_now_ctx', 'TODAY'), ('seam_live_ctx', 'GO-LIVE')],
            [('radome_now_wire', 'TODAY - radome joint STA 2.05'), ('radome_live_wire', 'GO-LIVE'), ('radome_now_ctx', 'TODAY'), ('radome_live_ctx', 'GO-LIVE')],
            [('cockpit_now_ctx', 'TODAY - cockpit roof / top fairing start'), ('cockpit_live_ctx', 'GO-LIVE'), ('junction_now_ctx', 'TODAY - belly fairing aft end'), ('junction_live_ctx', 'GO-LIVE')],
            [('tail_now_ctx', 'TODAY - tail cone'), ('tail_live_ctx', 'GO-LIVE (today\'s surface normals on the aft)'),
             ('light_now_ctx_r150', 'TODAY - side light'), ('light_live_ctx_r150', 'GO-LIVE')]], 520,
           title='Go-live preview: joints and transitions')
dt.save(os.path.join(OUT, 'golive_details.jpg'), quality=86)
lt = sheet([[('light_now_ctx_r60', 'TODAY - light from the front'), ('light_live_ctx_r60', 'GO-LIVE')],
            [('light_now_ctx_r150', 'TODAY - light from the side'), ('light_live_ctx_r150', 'GO-LIVE')],
            [('light_now_ctx_r240', 'TODAY - light from behind'), ('light_live_ctx_r240', 'GO-LIVE')]], 1000,
           title='Go-live preview: three light directions')
lt.save(os.path.join(OUT, 'golive_light.jpg'), quality=85)
print('ok', ov.size, cx.size, dt.size, lt.size)
