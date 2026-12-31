# pm_audit/18_wtn_uv_layout.jpg - review sheet for the WINGS / TAIL / NACELLES texture layouts (r5)
import sys, json, textwrap
from PIL import Image, ImageDraw, ImageFont
R = sys.argv[1]; TEX = sys.argv[2]; INFO = json.load(open(sys.argv[3])); OUT = sys.argv[4]
W = 1080; PAD = 18; BG = (24, 26, 30); HEAD = (16, 38, 82); ACC = (255, 196, 70); TXT = (225, 228, 232)
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
f_t = ImageFont.truetype(FB, 38); f_s = ImageFont.truetype(FR, 19); f_h = ImageFont.truetype(FB, 22); f_l = ImageFont.truetype(FB, 17); f_b = ImageFont.truetype(FR, 18)
blocks = []
def header():
    im = Image.new('RGB', (W, 110), HEAD); d = ImageDraw.Draw(im)
    d.text((PAD, 16), 'Wings, tail and nacelles: texture layouts', font=f_t, fill=(255, 255, 255))
    d.text((PAD, 66), 'Proposal r5 - built in a review copy, main file untouched', font=f_s, fill=(200, 210, 230)); return im
def title(t):
    im = Image.new('RGB', (W, 40), BG); ImageDraw.Draw(im).text((PAD, 10), t, font=f_h, fill=ACC); return im
def row(paths, labels, h):
    n = len(paths); w = (W - PAD * (n + 1)) // n; im = Image.new('RGB', (W, h + 8), BG)
    for i, (p, l) in enumerate(zip(paths, labels)):
        a = Image.open(p).convert('RGB'); a = a.resize((w, int(a.size[1] * w / a.size[0])), Image.LANCZOS)
        if a.size[1] > h: a = a.crop((0, (a.size[1] - h) // 2, w, (a.size[1] - h) // 2 + h))
        x = PAD + i * (w + PAD); im.paste(a, (x, 0))
        if l:
            d = ImageDraw.Draw(im); tw = d.textlength(l, font=f_l); d.rectangle((x, 0, x + tw + 12, 26), fill=(0, 0, 0)); d.text((x + 6, 3), l, font=f_l, fill=(255, 255, 255))
    return im
def para(t):
    lines = []
    for p in t.split('\n'): lines += textwrap.wrap(p, 98) + ['']
    im = Image.new('RGB', (W, 24 * len(lines) + 10), BG); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines): d.text((PAD, 4 + 24 * i), l, font=f_b, fill=TXT)
    return im
blocks.append(header())
blocks.append(title('The three 4K sheets (colour = livery areas, white = other parts)'))
blocks.append(row([TEX + '/tex_WINGS_test.png', TEX + '/tex_TAIL_test.png', TEX + '/tex_NACELLES_test.png'], ['Wings', 'Tail', 'Nacelles + pylons'], 335))
blocks.append(title('On the aircraft'))
blocks.append(row([R + '/r5_top.png', R + '/r5_bottom.png'], ['From above', 'From below'], 320))
blocks.append(row([R + '/r5_q_front_L.png', R + '/r5_q_rear_R.png'], ['Left wing and nacelle', 'Right wing'], 320))
blocks.append(row([R + '/r5_tail_L.png', R + '/r5_tail_R.png'], ['Tail, left side', 'Tail, right side'], 320))
blocks.append(row([R + '/r5_tail_top.png', R + '/r5_flaps_L.png'], ['Tailplane from above', 'Flaps and spoilers'], 320))
blocks.append(row([R + '/r5_nac_L_out.png', R + '/r5_nac_L_in.png'], ['Left nacelle, outboard', 'Left nacelle, inboard'], 320))
w_, t_, n_ = INFO['WINGS'], INFO['TAIL'], INFO['NACELLES']
blocks.append(para(
    'Every surface a livery goes on is laid out the way you see it, like the fuselage sheet: wings and tailplane from above and from below '
    'with the nose up, fin and nacelles from each side with the nose left or right. Flaps, ailerons, spoilers, rudder and elevators sit in '
    'place, so a stripe runs straight across them. The fin, rudder and dorsal fin are one piece per side. Each nacelle side is unrolled with '
    'its pylon above it.\n'
    'Detail: wings %.1f px/cm, tail %.1f, nacelles %.1f (fuselage 3.8). Parts you only see when something moves (flap noses, spoiler '
    'undersides, the inside of the engine cowl doors) are packed around the edges at a bit less; parts that are always hidden at very little.\n'
    'Checked: every face has a place, nothing is mirrored apart from a few hairline slivers, and almost no texels are shared between surfaces (under 0.01 percent, in hidden corners).'
    % (w_['density_px_per_m'] / 100, t_['density_px_per_m'] / 100, n_['density_px_per_m'] / 100)))
H = sum(b.size[1] for b in blocks) + 10; S = Image.new('RGB', (W, H), BG); y = 0
for b in blocks: S.paste(b, (0, y)); y += b.size[1]
S.save(OUT, quality=90); print(S.size)
