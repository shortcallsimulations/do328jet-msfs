# Review sheets for house livery r4 (renders of our own model only - no photo content).
import sys
from PIL import Image, ImageDraw, ImageFont
R = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/do328/livery4/rend2/'
OUT = '/home/claude/do328/livery4/'
INTER = '/usr/share/fonts/opentype/inter/'
F = lambda n, s: ImageFont.truetype(INTER + n, s)
ROWS = [('FOURBARS', '2  FOUR BARS', ['Navy, four gold captain\'s-stripe bars', 'from the nose up the fin; our own', 'pilot-wings badge with SC.', 'Font: D-DIN Expanded.']),
        ('HOLDSHORT', '3  HOLD SHORT', ['White over asphalt; the hold-short', 'marking is the cheatline; titles as', 'airport signs; the fin is a location', 'sign; REG on a red mandatory sign.', 'Font: D-DIN Condensed.']),
        ('APPROACH', '6  APPROACH PLATE', ['Chart paper; magenta inbound course,', 'fixes ONCAL / SHORT / RSRVE,', 'DME arcs, localizer feather;', 'compass rose on the fin; navy', 'profile band below. Font: D-DIN.']),
        ('MEMPHIS', "7  MEMPHIS '98", ['Late-90s pop: grape belly band with a', 'squiggle edge and confetti, teal fin,', 'chunky italic titles with a hard', 'pink shadow.', 'Font: Inter Display Black Italic.'])]
BG, INK, MUTE = (24, 27, 33), (238, 240, 244), (160, 168, 180)
import numpy as np
def autocrop(im, aspect, margin=0.05):
    a = np.asarray(im).astype(int); bg = a[5, 5]; m = np.abs(a - bg).max(-1) > 12
    ys, xs = np.nonzero(m); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    w, h = (x1 - x0) * (1 + 2 * margin), (y1 - y0) * (1 + 2 * margin); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if w / h < aspect: w = h * aspect
    else: h = w / aspect
    W_, H_ = im.size
    if w > W_: w = W_; h = w / aspect
    if h > H_: h = H_; w = h * aspect
    cx = min(max(cx, w / 2), W_ - w / 2); cy = min(max(cy, h / 2), H_ - h / 2)
    return im.crop((int(cx - w / 2), int(cy - h / 2), int(cx + w / 2), int(cy + h / 2)))
def crop_side(im): return autocrop(im, 1920 / 700, 0.03)
# sheet 1: 3/4 front LH, rear 3/4 RH, RH profile
LW, TW, TH, SW, G = 430, 720, 405, 1112, 14
W = LW + 2 * TW + SW + 5 * G; H = 150 + 4 * (TH + G) + 70
s = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(s)
d.text((G + 6, 26), 'SHORT CALL SIMULATIONS  -  house livery round 4', font=F('InterDisplay-Bold.otf', 46), fill=INK)
d.text((G + 6, 88), 'Concept renders on our 328JET model (side-projected art, not the final UV paint). Our own designs; REG is a placeholder.', font=F('Inter-Regular.otf', 24), fill=MUTE)
for i, (k, title, lines) in enumerate(ROWS):
    y = 150 + i * (TH + G)
    d.rectangle([G, y, G + LW, y + TH], fill=(32, 36, 44))
    d.text((G + 22, y + 22), title, font=F('InterDisplay-Bold.otf', 34), fill=INK)
    for j, ln in enumerate(lines): d.text((G + 22, y + 82 + j * 34), ln, font=F('Inter-Regular.otf', 23), fill=MUTE)
    x = G + LW + G
    for v, box in (('hero_lh', (150, 100, 1600, 916)), ('rear_rh', (110, 140, 1510, 928))):
        im = Image.open(R + '%s_%s.png' % (k, v)).convert('RGB').crop(box).resize((TW, TH), Image.LANCZOS); s.paste(im, (x, y)); x += TW + G
    im = autocrop(Image.open(R + '%s_side_rh.png' % k).convert('RGB'), SW / TH, 0.03).resize((SW, TH), Image.LANCZOS); s.paste(im, (x, y))
d.text((G + 6, H - 50), 'Views per row: front 3/4 (left side), rear 3/4 (right side), right-side profile.  Fonts are SIL OFL.', font=F('Inter-Regular.otf', 22), fill=MUTE)
s.save(OUT + 'house_livery_r4.jpg', quality=90)
# sheet 2: both profiles per design
PW = 1400; PH = int(PW * 700 / 1920)
W2 = 2 * PW + 3 * G; H2 = 110 + 4 * (PH + 50 + G)
s2 = Image.new('RGB', (W2, H2), BG); d2 = ImageDraw.Draw(s2)
d2.text((G + 6, 24), 'House livery round 4  -  left and right profiles', font=F('InterDisplay-Bold.otf', 42), fill=INK)
for i, (k, title, _) in enumerate(ROWS):
    y = 110 + i * (PH + 50 + G)
    d2.text((G + 6, y + 6), title, font=F('InterDisplay-Bold.otf', 30), fill=INK)
    for j, v in enumerate(('side_lh', 'side_rh')):
        im = crop_side(Image.open(R + '%s_%s.png' % (k, v)).convert('RGB')).resize((PW, PH), Image.LANCZOS); s2.paste(im, (G + j * (PW + G), y + 50))
s2.save(OUT + 'house_livery_r4_profiles.jpg', quality=90)
print('sheets', s.size, s2.size)
