# Fan-blade unwrap r1b review sheet: ENGINE UV sheet before / after + test-grid renders + numbers.
#   python3 mk_sheet.py <plan.npz> <render dir> <out.jpg>
import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
PLAN, REND, OUT = sys.argv[1:4]
P = np.load(PLAN); RPT = json.load(open(PLAN + '.json')); lab = P['lab']; names = [str(n) for n in P['names']]
occ = np.load('occ_other.npy'); fan_old = np.load('occ_fan.npy')
F = '/usr/share/fonts/opentype/inter/Inter-%s.otf'
f_t = ImageFont.truetype(F % 'SemiBold', 46); f_h = ImageFont.truetype(F % 'SemiBold', 30); f_b = ImageFont.truetype(F % 'Regular', 25); f_s = ImageFont.truetype(F % 'Regular', 21)
W = 2400; BG = (246, 246, 244); INK = (28, 28, 30); MUT = (100, 100, 105)
GRP = {'blade_front': ('Blade, front side', (232, 120, 34)), 'blade_back': ('Blade, back side', (243, 178, 52)), 'blade_tip': ('Blade tip', (214, 64, 64)),
       'spinner': ('Spinner (4 quarters)', (54, 128, 214)), 'hub_band': ('Hub (4 quarters)', (70, 170, 110)), 'tip': ('Spinner tip parts', (150, 90, 200)),
       'hidden': ('Hidden faces (low density)', (170, 170, 175))}
def grp(n):
    if n in ('blade_front', 'blade_back', 'blade_tip'): return n
    if n.startswith('spinner_') and n[-1].isdigit(): return 'spinner'
    if n.startswith('hub_band'): return 'hub_band'
    if n in ('blade_root', 'hub_disc') or n.endswith('_b'): return 'hidden'
    return 'tip'
def panel(before):
    N = occ.shape[0]; img = np.full((N, N, 3), 18, np.uint8); img[occ] = (88, 88, 92)
    if before: img[fan_old] = (232, 120, 34)
    else:
        for i, n in enumerate(names): img[lab == i] = GRP[grp(n)][1]
    return Image.fromarray(img).resize((1130, 1130), Image.BOX)
def ren(n): return Image.open('%s/fan_%s.png' % (REND, n)).convert('RGB').resize((1130, 848), Image.LANCZOS)
H = 3640; S = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(S)
d.text((60, 44), 'DO328JET fan-blade unwrap r1b: review copy (nothing deployed)', font=f_t, fill=INK)
d.text((60, 108), 'ENGINE texture sheet (4K). Only ENG_Fan_L / _R change; the other 16 ENGINE objects keep their islands and paint.', font=f_b, fill=MUT)
y = 170
for k, (t, im) in enumerate((('Shipped v1.58: fan islands in orange (170 per fan, 340 in all)', panel(True)), ('Proposed: 17 islands shared by both fans', panel(False)))):
    x = 60 + k * 1150; d.text((x, y), t, font=f_h, fill=INK); S.paste(im, (x, y + 46))
y += 46 + 1130 + 20
lx = 1210
for key in ('blade_front', 'blade_back', 'blade_tip', 'spinner', 'hub_band', 'tip', 'hidden'):
    t, c = GRP[key]; d.rectangle((lx, y + 6, lx + 26, y + 32), fill=c); d.text((lx + 38, y + 4), t, font=f_s, fill=INK); lx += 38 + int(d.textlength(t, font=f_s)) + 30
    if lx > 2250: lx = 1210; y += 36
d.rectangle((60, y + 6, 86, y + 32), fill=(88, 88, 92)); d.text((98, y + 4), 'Other ENGINE islands (unchanged)', font=f_s, fill=INK)
d.rectangle((520, y + 6, 546, y + 32), fill=(232, 120, 34)); d.text((558, y + 4), 'Shipped fan islands', font=f_s, fill=INK)
y += 70
d.text((60, y), 'Test grid, same camera (one square = 64 px of the 4K sheet; smaller squares = sharper paint)', font=f_h, fill=INK); y += 46
for k, (t, n) in enumerate((('Shipped UVs', 'before_inlet'), ('Proposed UVs', 'after_inlet'))):
    x = 60 + k * 1150; S.paste(ren(n), (x, y)); d.rectangle((x, y, x + 300, y + 44), fill=(0, 0, 0)); d.text((x + 14, y + 8), t, font=f_h, fill=(255, 255, 255))
y += 848 + 20
for k, (t, n) in enumerate((('Proposed: fan alone, from the front', 'after_iso_front'), ('Proposed: from behind (hub back face is hidden in the engine)', 'after_iso_rear'))):
    x = 60 + k * 1150; S.paste(ren(n), (x, y)); tw = d.textlength(t, font=f_s); d.rectangle((x, y, x + tw + 28, y + 40), fill=(0, 0, 0)); d.text((x + 14, y + 8), t, font=f_s, fill=(255, 255, 255))
y += 848 + 34
pc = RPT['px_per_cm']
rows = [('', 'Shipped', 'Proposed'),
        ('Blades (both sides)', '6.5 px/cm', '%.1f px/cm  (%.1fx)' % (pc['blade'], pc['blade'] / 6.47)),
        ('Spinner, hub, tip parts', '6.5 px/cm', '%.1f px/cm  (%.1fx)' % (pc['hub'], pc['hub'] / 6.47)),
        ('Hidden faces', '6.5 px/cm', '%.1f px/cm' % pc['hidden']),
        ('Fan share of the sheet', '9.7 %', '%.1f %%' % (100 * RPT['new_uv_used'])),
        ('Islands', '340', '17 (22 blades and both fans stacked)')]
cx = [60, 520, 820]
for i, r in enumerate(rows):
    for j, c in enumerate(r): d.text((cx[j], y + i * 38), c, font=f_h if i == 0 else f_b, fill=INK if j or i == 0 else MUT)
nx = 1320; notes = ['Stretch: blade sides and hub within 1 %, spinner quarters within about 10 %.',
                    'Gaps: %.0f px to other islands, %.0f px between fan islands.' % (RPT['gap_to_other_px'], RPT['gap_between_new_px']),
                    'Today\'s fan paint is carried over to the new layout, so the',
                    'new UVs could ship with the same look before any repaint.',
                    'Painter: bake one blade (stacked ones offset), then repaint',
                    'the fan at the new density.']
for i, t in enumerate(notes): d.text((nx, y + i * 36), t, font=f_s, fill=INK)
S = S.crop((0, 0, W, y + 6 * 38 + 40))
S.save(OUT, quality=90)
print(OUT, S.size)
