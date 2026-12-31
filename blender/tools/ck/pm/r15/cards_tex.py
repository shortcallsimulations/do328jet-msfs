# DO328_PM_CARDS_ALBD.PNG (r15 item 7): two generic compass-correction cards for the LH A-post (no registration, no maker names).
from PIL import Image, ImageDraw, ImageFont
W = H = 512; BG = (40, 40, 42)
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
F = '/tmp/claude-0/'
fb = lambda s: ImageFont.truetype(F + 'Inter-Bold.ttf', s); fr = lambda s: ImageFont.truetype(F + 'Inter-Medium.ttf', s)
CARD = [(6, 50, 250, 360), (262, 50, 506, 360)]
INK = (28, 28, 30); CREAM = (238, 231, 210); BLUE = (70, 110, 170)
def ctext(x0, x1, y, s, f):
    w = d.textlength(s, font=f); d.text(((x0 + x1) / 2 - w / 2, y), s, fill=INK, font=f)
def table(x0, y0, x1, rows, f, rh=22):
    n = len(rows[0]); cw0 = 52; cw = (x1 - x0 - cw0) / (n - 1)
    for r, row in enumerate(rows):
        y = y0 + r * rh
        d.line((x0, y, x1, y), fill=INK, width=1)
        for c, s in enumerate(row):
            cx0 = x0 if c == 0 else x0 + cw0 + (c - 1) * cw; cx1 = x0 + cw0 if c == 0 else cx0 + cw
            ctext(cx0, cx1, y + 4, s, fb(12) if c == 0 else f)
    y = y0 + len(rows) * rh; d.line((x0, y, x1, y), fill=INK, width=1)
    d.line((x0, y0, x0, y), fill=INK, width=1); d.line((x1, y0, x1, y), fill=INK, width=1)
    for c in range(n):
        cx = x0 + cw0 + c * cw if c < n - 1 else None
        if cx: d.line((cx, y0, cx, y), fill=INK, width=1)
    return y
cards = [
    ('COMPASS', 'CORRECTION CARD', [['FOR', 'N', '30', '60', 'E', '120', '150'], ['STEER', '359', '29', '61', '91', '119', '151'],
                                    ['FOR', 'S', '210', '240', 'W', '300', '330'], ['STEER', '181', '211', '241', '271', '299', '329']],
     ['CALIBRATED WITH', 'AVIONICS AND', 'WSHLD HEAT ON']),
    ('STANDBY COMPASS', 'DEVIATION', [['FOR', 'N', '30', '60', 'E', '120', '150'], ['STEER', '2', '31', '60', '89', '118', '149'],
                                      ['FOR', 'S', '210', '240', 'W', '300', '330'], ['STEER', '178', '209', '242', '272', '301', '331']],
     ['WIPERS AND', 'WSHLD HEAT OFF', '']),
]
for (x0, y0, x1, y1), (t1, t2, rows, notes) in zip(CARD, cards):
    d.rectangle((x0, y0, x1, y1), fill=CREAM)
    d.rounded_rectangle((x0 + 7, y0 + 7, x1 - 7, y1 - 7), 6, outline=INK, width=2)
    ctext(x0, x1, y0 + 16, t1, fb(19)); ctext(x0, x1, y0 + 40, t2, fb(15))
    y = table(x0 + 14, y0 + 70, x1 - 14, rows, fr(12))
    for k, s in enumerate(notes):
        if s: ctext(x0, x1, y + 12 + k * 18, s, fr(13))
    yy = y1 - 50
    d.text((x0 + 18, yy), 'DATE', fill=INK, font=fb(11)); d.line((x0 + 56, yy + 13, x1 - 70, yy + 13), fill=INK, width=1)
    d.rectangle((x1 - 60, y1 - 34, x1 - 16, y1 - 18), fill=BLUE)
im.save('DO328_PM_CARDS_ALBD.PNG', optimize=True); print(im.size)
