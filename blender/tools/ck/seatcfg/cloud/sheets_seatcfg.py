# seat-layout switch review sheets (model renders + EFB preview shots only - no reference photos)
import sys, os, textwrap, json
from PIL import Image, ImageDraw, ImageFont, ImageChops
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'; FR = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf'
RN = sys.argv[1]; EFB = sys.argv[2]; TXT = json.load(open(sys.argv[3])); OUT = '/mnt/user-data/outputs/pm_audit/'; os.makedirs(OUT, exist_ok=True); GAP = 6
def lab(im, t):
    d = ImageDraw.Draw(im); f = ImageFont.truetype(FB, 20); w = int(d.textlength(t, font=f)) + 12
    d.rectangle([0, 0, w, 28], fill=(0, 0, 0)); d.text((6, 3), t, font=f, fill=(255, 220, 0)); return im
def fit(path, h, t):
    im = Image.open(path).convert('RGB'); im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS); return lab(im, t)
def fitw(path, w, t):
    im = Image.open(path).convert('RGB'); im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS); return lab(im, t)
def row(ims):
    h = max(i.height for i in ims); w = sum(i.width for i in ims) + GAP * (len(ims) - 1)
    r = Image.new('RGB', (w, h), (12, 12, 14)); x = 0
    for i in ims: r.paste(i, (x, 0)); x += i.width + GAP
    return r
def col(ims):
    w = max(i.width for i in ims); h = sum(i.height for i in ims) + GAP * (len(ims) - 1)
    r = Image.new('RGB', (w, h), (12, 12, 14)); y = 0
    for i in ims: r.paste(i, (0, y)); y += i.height + GAP
    return r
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
R = lambda lay, v: RN + '%s_%s.jpg' % (lay, v)
NAME = {'L31': '31 seats (default, today)', 'L30': '30 seats', 'L32': '32 seats'}
# regression: the 31 layout must look exactly like today's model
reg = {}
for v in ('plan', 'fwd_aft_L', 'aft_fwd'):
    a = Image.open(R('L31', v)).convert('RGB'); b = Image.open(R('before', v)).convert('RGB')
    d = ImageChops.difference(a, b).convert('L'); reg[v] = round(sum(1 for p in d.getdata() if p > 24) / (d.width * d.height) * 100, 3)
print('regression % pixels > 24:', reg)
W = 2400
A = caption(col([fitw(R(l, 'plan'), W, NAME[l]) for l in ('L31', 'L30', 'L32')]), 'Plan views (nose left, LH side at the bottom)', TXT['A'] + ['31-layout vs today\'s model, pixels changed: ' + ', '.join('%s %.3f %%' % kv for kv in reg.items())], W)
page([A], OUT + '32a_seatcfg_plan.jpg', 'Seat layout switch 30 / 31 / 32  -  plan')
B1 = caption(shrink(row([fit(R(l, 'fwd_aft_L'), 520, NAME[l]) for l in ('L31', 'L30', 'L32')]), W), 'From the front, along the LH singles', TXT['B1'], W)
B2 = caption(shrink(row([fit(R(l, 'aft_left'), 520, NAME[l]) for l in ('L31', 'L30', 'L32')]), W), 'Aft LH row beside the lavatory', TXT['B2'], W)
B3 = caption(shrink(row([fit(R(l, 'aft_left_hi'), 520, NAME[l]) for l in ('L31', 'L30', 'L32')]), W), 'Aft LH row from the aisle (high)', TXT['B3'], W)
page([B1, B2, B3], OUT + '32b_seatcfg_cabin.jpg', 'Seat layout switch 30 / 31 / 32  -  cabin')
C1 = caption(col([fitw(R(l, 'psu_fwd'), W, NAME[l] + ' - LH PSUs, rows 1-7 (from below)') for l in ('L31', 'L30', 'L32')]), 'LH passenger service units, forward', TXT['C1'], W)
C2 = caption(shrink(row([fit(R(l, 'psu_aft'), 380, NAME[l]) for l in ('L31', 'L30', 'L32')]), W), 'LH PSUs, aft rows (32: two reading lights for the double)', TXT['C2'], W)
C3 = caption(shrink(row([fit(R(l, 'placards_aft'), 470, NAME[l]) for l in ('L31', 'L30', 'L32')]), W), 'LH row placards, aft', TXT['C3'], W)
page([C1, C2, C3], OUT + '32c_seatcfg_psu_placards.jpg', 'Seat layout switch 30 / 31 / 32  -  PSUs and row placards')
D1 = caption(shrink(row([fit(EFB + 'wb_%s.png' % n, 900, 'W&B, %s seats' % n) for n in ('31', '30', '32')] + [fit(EFB + 'settings_aircraft.png', 900, 'Settings > Aircraft')]), W), 'EFB (preview harness)', TXT['D1'], W)
page([D1], OUT + '32d_seatcfg_efb.jpg', 'Seat layout switch 30 / 31 / 32  -  EFB')
