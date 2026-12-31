# cabin fix batch cpm2 review sheets (outputs only: they contain reference-photo content - never committed / packaged / published)
import sys, json, textwrap, os
from PIL import Image, ImageDraw, ImageFont
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'; FR = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf'
P = '/mnt/user-data/uploads/DO328 Jet/Cabin/'; R1 = '/mnt/user-data/uploads/do328jet/blender/review/_jpg/cpm1/'
RN = '/mnt/user-data/uploads/do328jet/blender/review/_jpg/cpm2/%s/' % sys.argv[1]; RB = '/mnt/user-data/uploads/do328jet/blender/review/_jpg/cpm2/%s/' % (sys.argv[3] if len(sys.argv) > 3 else sys.argv[1])
idx = json.load(open('/home/claude/do328/cabin/photo_index.json'))
OUT = '/mnt/user-data/outputs/pm_audit/'; os.makedirs(OUT, exist_ok=True)
GAP = 6
def lab(im, t):
    d = ImageDraw.Draw(im); f = ImageFont.truetype(FB, 18); w = int(d.textlength(t, font=f)) + 12
    d.rectangle([0, 0, w, 26], fill=(0, 0, 0)); d.text((6, 3), t, font=f, fill=(255, 220, 0)); return im
def fit(path, h, t):
    im = Image.open(path).convert('RGB'); im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS); return lab(im, t)
def row(ims, bg=(12, 12, 14)):
    h = max(i.height for i in ims); w = sum(i.width for i in ims) + GAP * (len(ims) - 1)
    r = Image.new('RGB', (w, h), bg); x = 0
    for i in ims: r.paste(i, (x, 0)); x += i.width + GAP
    return r
def photo(n, h): return fit(P + idx[n][0], h, 'photo %s' % n)
def before(v, h, t='before (v1.13)'): return fit(RB + 'before_%s.jpg' % v, h, t)
def after(v, h, t='after (cpm2)'): return fit(RN + 'after_%s.jpg' % v, h, t)
def caption(img, title, lines, w):
    f1 = ImageFont.truetype(FB, 24); f2 = ImageFont.truetype(FR, 20)
    w = max(w, img.width); txt = []
    for l in lines: txt += textwrap.wrap(l, int(w / 10.2)) or ['']
    h = 40 + 26 * len(txt) + 10
    c = Image.new('RGB', (w, img.height + h), (24, 25, 28)); c.paste(img, ((w - img.width) // 2, 0))
    d = ImageDraw.Draw(c); d.text((12, img.height + 8), title, font=f1, fill=(255, 220, 0))
    for i, l in enumerate(txt): d.text((12, img.height + 40 + 26 * i), l, font=f2, fill=(235, 235, 235))
    return c
def page(blocks, out, head):
    W = max(b.width for b in blocks); H = sum(b.height for b in blocks) + 60 + 8 * len(blocks)
    Pg = Image.new('RGB', (W, H), (12, 12, 14)); d = ImageDraw.Draw(Pg); d.text((12, 14), head, font=ImageFont.truetype(FB, 28), fill=(255, 255, 255))
    y = 60
    for b in blocks: Pg.paste(b, ((W - b.width) // 2, y)); y += b.height + 8
    Pg.save(out, quality=86); print(out, Pg.size)
def shrink(im, wmax):
    return im if im.width <= wmax else im.resize((wmax, int(im.height * wmax / im.width)), Image.LANCZOS)
W = 2200; TXT = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {}
H = 460
A1 = caption(shrink(row([photo('40', H), before('p40_seats', H), after('p40_seats', H)]), W), '[1] Seats - side (photo 40)', TXT.get('A1', []), W)
A2 = caption(shrink(row([before('s_front_L', 400), after('s_front_L', 400), before('s_front_R', 400), after('s_front_R', 400)]), W), '[1] Seats - front close-ups (LH single row 5, RH double row 6)', TXT.get('A2', []), W)
A3 = caption(shrink(row([photo('27', H), before('p27_seatback', H), after('p27_seatback', H), before('s_rear_L', H), after('s_rear_L', H)]), W), '[1] Seats - back (photo 27)', TXT.get('A3', []), W)
A4 = caption(shrink(row([before('h_row1_L', 420), after('h_row1_L', 420), before('h_row1_R', 420), after('h_row1_R', 420)]), W), '[1] Row 1 - three-point harness re-laid on the new backs', TXT.get('A4', []), W)
page([A1, A2, A3, A4], OUT + '29a_cpm2_seats.jpg', 'Cabin fix batch cpm2  -  A: seats')
B1 = caption(shrink(row([photo('45', 560), before('p45_psu', 560), after('p45_psu', 560), before('psu_obl', 560), after('psu_obl', 560)]), W), '[3] Passenger service unit (photo 45)', TXT.get('B1', []), W)
B2 = caption(shrink(row([photo('51', 560), before('p51_window', 560), after('p51_window', 560), before('win_obl', 560), after('win_obl', 560)]), W), '[4] Window bezel (photo 51)', TXT.get('B2', []), W)
B3 = caption(shrink(row([before('p51_window_closed', 460, 'before, shade closed'), after('p51_window_closed', 460, 'after, shade closed'),
                         before('win_obl_closed', 460, 'before, shade closed'), after('win_obl_closed', 460, 'after, shade closed')]), W),
             '[4] Window shade closed (clip end pose)', TXT.get('B3', []), W)
page([B1, B2, B3], OUT + '29b_cpm2_psu_window.jpg', 'Cabin fix batch cpm2  -  B: service unit, window bezel')
C1 = caption(shrink(row([photo('49', 500), before('p49_aft', 500), after('p49_aft', 500)]), W), '[2] [5] Carpet + sidewall colour - aisle looking aft (photo 49)', TXT.get('C1', []), W)
C2 = caption(shrink(row([photo('50', 500), before('p50_fwd', 500), after('p50_fwd', 500)]), W), 'Aisle looking forward (photo 50, galley hidden as in round 1)', TXT.get('C2', []), W)
page([C1, C2], OUT + '29c_cpm2_aisle.jpg', 'Cabin fix batch cpm2  -  C: aisle (carpet, sidewall)')
