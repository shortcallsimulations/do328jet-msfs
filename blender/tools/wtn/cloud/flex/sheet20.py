# pm_audit/20_wing_flex.jpg + 20_wing_flex_turbulence.gif - review of the proposed wing flex (v1.10 test export)
#   python3 sheet20.py <render dir> <gif_frames.json> <out jpg> <out gif>
import sys, json, textwrap
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R, GJ, OUT, OUTG = sys.argv[1:5]
W = 1080; PAD = 18; BG = (24, 26, 30); HEAD = (16, 38, 82); ACC = (255, 196, 70); TXT = (225, 228, 232); SKY = (152, 158, 168)
LINE = (255, 120, 40)
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
f_t = ImageFont.truetype(FB, 38); f_s = ImageFont.truetype(FR, 19); f_h = ImageFont.truetype(FB, 22); f_l = ImageFont.truetype(FB, 17); f_b = ImageFont.truetype(FR, 18)
def rgba(n): return Image.open('%s/f1_%s.png' % (R, n)).convert('RGBA')
def outline(im):
    a = np.array(im)[:, :, 3] > 127
    er = np.array(Image.fromarray((a * 255).astype('uint8')).filter(ImageFilter.MinFilter(3))) > 0
    e = a & ~er
    return e
def comp(im, ref_edge=None):
    bg = Image.new('RGBA', im.size, SKY + (255,)); bg.alpha_composite(im); out = bg.convert('RGB')
    if ref_edge is not None:
        arr = np.array(out); e = np.array(Image.fromarray((ref_edge * 255).astype('uint8')).filter(ImageFilter.MaxFilter(3))) > 0
        arr[e] = LINE; out = Image.fromarray(arr)
    return out
def label(im, txt, sub=None):
    d = ImageDraw.Draw(im); tw = d.textlength(txt, font=f_l); d.rectangle((0, 0, tw + 12, 26), fill=(0, 0, 0)); d.text((6, 3), txt, font=f_l, fill=(255, 255, 255))
    if sub:
        sw = d.textlength(sub, font=f_l); d.rectangle((im.size[0] - sw - 12, 0, im.size[0], 26), fill=(0, 0, 0)); d.text((im.size[0] - sw - 6, 3), sub, font=f_l, fill=ACC)
    return im
def fit(im, w):
    return im.resize((w, int(im.size[1] * w / im.size[0])), Image.LANCZOS)
def title(t):
    im = Image.new('RGB', (W, 40), BG); ImageDraw.Draw(im).text((PAD, 10), t, font=f_h, fill=ACC); return im
def para(t):
    lines = []
    for p in t.split('\n'): lines += textwrap.wrap(p, 98) + ['']
    im = Image.new('RGB', (W, 24 * len(lines) + 10), BG); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines): d.text((PAD, 4 + 24 * i), l, font=f_b, fill=TXT)
    return im
def padrow(im):
    row = Image.new('RGB', (W, im.size[1] + 10), BG); row.paste(im, (PAD, 0)); return row
def row2(a, b, h, labs=(None, None)):
    w = (W - 3 * PAD) // 2; im = Image.new('RGB', (W, h + 8), BG)
    for i, x in enumerate((a, b)):
        x = fit(x, w)
        if labs[i]: x = label(x, labs[i])
        if x.size[1] > h: x = x.crop((0, (x.size[1] - h) // 2, w, (x.size[1] - h) // 2 + h))
        im.paste(x, (PAD + i * (w + PAD), 0))
    return im
blocks = []
hd = Image.new('RGB', (W, 110), HEAD); d = ImageDraw.Draw(hd)
d.text((PAD, 16), 'Wing flex: how much?', font=f_t, fill=(255, 255, 255))
d.text((PAD, 66), 'v1.10 proposal - rendered from a test export of the sim model, nothing in the sim yet', font=f_s, fill=(200, 210, 230)); blocks.append(hd)
ref = rgba('ground_front_wingL'); E = outline(ref)
blocks.append(title('Left wing from straight ahead, true scale (orange line = the wing on the ground)'))
for st, lab, sub in (('ground', 'On the ground (as modelled)', 'tip 0'), ('cruise', 'Cruise, 1 g', 'tip +15 cm'),
                     ('bump', 'Bump in turbulence, 1.5 g', 'tip +20 cm'), ('pull', 'Hard pull-up, 2.5 g', 'tip +30 cm')):
    im = comp(rgba('%s_front_wingL' % st), None if st == 'ground' else E)
    blocks.append(padrow(label(fit(im, W - 2 * PAD), lab, sub)))
blocks.append(title('Whole aircraft in cruise'))
refF = outline(rgba('ground_front_full'))
blocks.append(padrow(label(fit(comp(rgba('cruise_front_full'), refF), W - 2 * PAD), 'Cruise, 1 g', 'orange = on the ground')))
blocks.append(row2(Image.open('%s/f1_cruise_q_front_L.png' % R).convert('RGB'), Image.open('%s/f1_pull_te_L.png' % R).convert('RGB'), 320,
                   ('Cruise, 1 g', 'Flap, spoilers, aileron at 2.5 g')))
G = json.load(open(GJ)); fr = G['frames']; ds = [(f - 50) / 50 * 0.40 for f in fr]
i0, i1 = int(np.argmin(ds)), int(np.argmax(ds))
blocks.append(title('Moderate turbulence (see the animated GIF): lowest and highest moment'))
def gfr(i): return comp(Image.open('%s/f1_gif_%03d.png' % (R, i)).convert('RGBA').resize(ref.size, Image.LANCZOS), E)
for i, lab in ((i0, 'Lowest moment'), (i1, 'Highest moment')):
    blocks.append(padrow(label(fit(gfr(i), W - 2 * PAD), lab, 'tip %+d cm' % round(ds[i] * 100))))
blocks.append(para(
    'What moves: the whole wing bends smoothly from the root, most at the tip, and everything on it goes along - nacelles and engines, '
    'flaps, spoilers, ailerons, de-ice boots, tip lights. The flaps and spoilers bend with the wing, so no gaps open even with them out.\n'
    'How much (my estimate for a wing this size and stiffness): tips about 15 cm (6 in) higher in cruise than on the ground, about 20 cm '
    'in a 1.5 g bump and 30 cm in a 2.5 g pull; on the ground full tanks sag the tips a couple of centimetres. In turbulence the tips bob a few '
    'centimetres and ring briefly after a jolt, about 2.5 times a second; landings and rough taxiways give a small bounce too.\n'
    'Driven by our own systems code from the load factor, weight, fuel and airspeed - not the sim\'s built-in wing-flex value, which other '
    'developers report as uneven between the left and right wing in 2024.\n'
    'Easy to change later: one number scales all of it (more or less flex), without touching the model.'))
H = sum(x.size[1] for x in blocks) + 10; S = Image.new('RGB', (W, H), BG); y = 0
for x in blocks: S.paste(x, (0, y)); y += x.size[1]
S.save(OUT, quality=90); print(S.size)
# GIF
frames = []
for i, f in enumerate(fr):
    im = fit(gfr(i), 960)
    d = ImageDraw.Draw(im); t = 'tip %+d cm' % round(ds[i] * 100); tw = d.textlength(t, font=f_l)
    d.rectangle((960 - tw - 14, 0, 960, 26), fill=(0, 0, 0)); d.text((960 - tw - 7, 3), t, font=f_l, fill=ACC)
    d.rectangle((0, 0, 470, 26), fill=(0, 0, 0)); d.text((6, 3), 'moderate turbulence, cruise (orange = on the ground)', font=f_l, fill=(255, 255, 255))
    frames.append(im.convert('P', palette=Image.ADAPTIVE, colors=128))
frames[0].save(OUTG, save_all=True, append_images=frames[1:], duration=int(1000 / G['fps']), loop=0, optimize=True)
print('gif', len(frames))
