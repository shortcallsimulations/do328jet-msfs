# cabin fix batch cpm5 review sheets (outputs only: they contain reference-photo content - never committed / packaged / published)
import sys, json, textwrap, os
from PIL import Image, ImageDraw, ImageFont
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'; FR = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf'
P = '/home/claude/do328/refphotos_session/partition/'
RN = '/mnt/user-data/uploads/do328jet/blender/review/_jpg/cpm5/%s/' % sys.argv[1]
OUT = '/mnt/user-data/outputs/pm_audit/'; os.makedirs(OUT, exist_ok=True); GAP = 6
TXT = json.load(open(sys.argv[2]))
PH = {'60': 'p60_cabin_fwd.jpg', '61': 'p61_ckpt_door.webp', '62': 'p62_rh_bulkhead.webp', '63': 'p63_main_door.webp', '64': 'p64_rh_exit.webp'}
def lab(im, t):
    d = ImageDraw.Draw(im); f = ImageFont.truetype(FB, 18); w = int(d.textlength(t, font=f)) + 12
    d.rectangle([0, 0, w, 26], fill=(0, 0, 0)); d.text((6, 3), t, font=f, fill=(255, 220, 0)); return im
def fit(path, h, t):
    im = Image.open(path).convert('RGB'); im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS); return lab(im, t)
def row(ims):
    h = max(i.height for i in ims); w = sum(i.width for i in ims) + GAP * (len(ims) - 1)
    r = Image.new('RGB', (w, h), (12, 12, 14)); x = 0
    for i in ims: r.paste(i, (x, 0)); x += i.width + GAP
    return r
def photo(n, h): return fit(P + PH[n], h, 'photo p%s' % n)
def before(v, h): return fit(RN + 'before_%s.jpg' % v, h, 'before (v1.17)')
def after(v, h): return fit(RN + 'after_%s.jpg' % v, h, 'after (cpm5)')
def shrink(im, wmax): return im if im.width <= wmax else im.resize((wmax, int(im.height * wmax / im.width)), Image.LANCZOS)
def caption(img, title, lines, w):
    f1 = ImageFont.truetype(FB, 24); f2 = ImageFont.truetype(FR, 20); w = max(w, img.width); txt = []
    for l in lines: txt += textwrap.wrap(l, int(w / 10.2)) or ['']
    c = Image.new('RGB', (w, img.height + 50 + 26 * len(txt)), (24, 25, 28)); c.paste(img, ((w - img.width) // 2, 0))
    d = ImageDraw.Draw(c); d.text((12, img.height + 8), title, font=f1, fill=(255, 220, 0))
    for i, l in enumerate(txt): d.text((12, img.height + 40 + 26 * i), l, font=f2, fill=(235, 235, 235))
    return c
def page(blocks, out, head):
    W = max(b.width for b in blocks); H = sum(b.height for b in blocks) + 60 + 8 * len(blocks)
    Pg = Image.new('RGB', (W, H), (12, 12, 14)); ImageDraw.Draw(Pg).text((12, 14), head, font=ImageFont.truetype(FB, 28), fill=(255, 255, 255))
    y = 60
    for b in blocks: Pg.paste(b, ((W - b.width) // 2, y)); y += b.height + 8
    Pg.save(out, quality=86); print(out, Pg.size)
W = 2400
A1 = caption(shrink(row([photo('60', 560), before('p60_fwd', 560), after('p60_fwd', 560)]), W), 'Forward partition from the cabin (photo p60)', TXT['A1'], W)
A2 = caption(shrink(row([before('c_door_exit', 520), after('c_door_exit', 520), after('p60_near', 520)]), W), 'Cockpit door, EXIT box, FA seat (close)', TXT['A2'], W)
page([A1, A2], OUT + '33a_cpm5_partition.jpg', 'Cabin fix batch cpm5  -  forward partition')
B1 = caption(shrink(row([photo('62', 700), before('p62_rhbulk', 700), after('p62_rhbulk', 700)]), W), 'RH partition panel (photo p62)', TXT['B1'], W)
B2 = caption(shrink(row([photo('64', 700), before('p64_rhexit', 700), after('p64_rhexit', 700), after('c_rhexit_frame', 700)]), W), 'RH forward exit (photo p64)', TXT['B2'], W)
page([B1, B2], OUT + '33b_cpm5_rh_side.jpg', 'Cabin fix batch cpm5  -  RH bulkhead and forward exit')
C1 = caption(shrink(row([photo('63', 760), before('p63_door', 760), after('p63_door', 760), after('c_curtain_open', 760)]), W), 'Main door from inside (photo p63)', TXT['C1'], W)
page([C1], OUT + '33c_cpm5_door.jpg', 'Cabin fix batch cpm5  -  main door area')
