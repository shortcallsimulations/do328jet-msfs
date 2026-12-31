# cabin fix batch cpm3 review sheets (outputs only: they contain reference-photo content - never committed / packaged / published)
import sys, json, textwrap, os
from PIL import Image, ImageDraw, ImageFont
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'; FR = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf'
P = '/mnt/user-data/uploads/DO328 Jet/Cabin/'
RN = '/mnt/user-data/uploads/do328jet/blender/review/_jpg/cpm3/%s/' % sys.argv[1]
idx = json.load(open('/home/claude/do328/cabin/photo_index.json'))
OUT = '/mnt/user-data/outputs/pm_audit/'; os.makedirs(OUT, exist_ok=True); GAP = 6
TXT = json.load(open(sys.argv[2]))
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
def photo(n, h): return fit(P + idx[n][0], h, 'photo %s' % n)
def before(v, h): return fit(RN + 'before_%s.jpg' % v, h, 'before (v1.14)')
def after(v, h): return fit(RN + 'after_%s.jpg' % v, h, 'after (cpm3)')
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
W = 2200
A1 = caption(shrink(row([photo('23', 560), before('g_face', 560), after('g_face', 560), after('g_coffee', 560)]), W), '[6] Galley face (photo 23)', TXT['A1'], W)
A2 = caption(shrink(row([photo('20', 520), before('p20_galley', 520), after('p20_galley', 520), before('g_floor', 520), after('g_floor', 520)]), W),
             '[6] Galley + service door area (photo 20)', TXT['A2'], W)
page([A1, A2], OUT + '30a_cpm3_galley.jpg', 'Cabin fix batch cpm3  -  A: galley')
B1 = caption(shrink(row([photo('43', 500), before('p43_bins_open', 500), after('p43_bins_open', 500)]), W), '[9] Bins open (photo 43)', TXT['B1'], W)
B2 = caption(shrink(row([photo('44', 500), before('b_placard', 500), after('b_placard', 500)]), W), '[9] MAX LOAD placard inside a bin (photo 44)', TXT['B2'], W)
page([B1, B2], OUT + '30b_cpm3_bins.jpg', 'Cabin fix batch cpm3  -  B: overhead bins')
