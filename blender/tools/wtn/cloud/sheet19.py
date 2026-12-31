# pm_audit/19_wtn_paint.jpg - review sheet for the WINGS / TAIL / NACELLES paint (v1.09 candidate, renders from the TEST export)
import sys, textwrap
from PIL import Image, ImageDraw, ImageFont
R = sys.argv[1]; MAPS = sys.argv[2]; OUT = sys.argv[3]
W = 1080; PAD = 18; BG = (24, 26, 30); HEAD = (16, 38, 82); ACC = (255, 196, 70); TXT = (225, 228, 232)
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
f_t = ImageFont.truetype(FB, 38); f_s = ImageFont.truetype(FR, 19); f_h = ImageFont.truetype(FB, 22); f_l = ImageFont.truetype(FB, 17); f_b = ImageFont.truetype(FR, 18)
blocks = []
def header():
    im = Image.new('RGB', (W, 110), HEAD); d = ImageDraw.Draw(im)
    d.text((PAD, 16), 'Wings, tail and nacelles: paint', font=f_t, fill=(255, 255, 255))
    d.text((PAD, 66), 'v1.09 candidate - rendered from a test export of the sim model, nothing deployed yet', font=f_s, fill=(200, 210, 230)); return im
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
r = lambda n: R + '/t2_' + n + '.png'
blocks.append(header())
blocks.append(title('Whole aircraft'))
blocks.append(row([r('whole_q'), r('whole_rear')], ['Front left', 'Rear right'], 330))
blocks.append(title('Wings'))
blocks.append(row([r('q_front_L'), r('q_rear_R')], ['Left wing from above', 'Right wing from behind'], 330))
blocks.append(row([r('flaps_L'), r('wing_under_L')], ['Flaps and spoilers', 'Left wing from below'], 330))
blocks.append(title('Tail'))
blocks.append(row([r('tail_L'), r('tail_q')], ['Fin and rudder, left side', 'Tailplane from above'], 330))
blocks.append(title('Nacelles'))
blocks.append(row([r('nac_L_out'), r('nac_exhaust_L')], ['Left nacelle and pylon', 'Exhaust'], 330))
blocks.append(title('The three 4K colour maps'))
blocks.append(row([MAPS + '/alb_WNG.png', MAPS + '/alb_TAIL.png', MAPS + '/alb_NAC.png'], ['Wings', 'Tail', 'Nacelles + pylons'], 335))
blocks.append(para(
    'Same treatment as the fuselage: white paint, every part keeps the colour it has in the sim today (black de-ice boots, green primer '
    'inside the cowl doors, dark exhaust), light grime, a little heavier around the engine exhausts. Each set also gets a baked shading and '
    'roughness map, so the sim shows soft shadowing in corners and joints. These renders do not show that shading; the sim will.\n'
    'Not in this step: rivets and panel-line detail on the wings, tail and nacelles. The fuselage has them; these sets have no normal map yet.\n'
    'Video memory: six new 4K maps, about the same amount the fuselage paint added in v1.07.\n'
    'Checked on the test export: every triangle and every animation is unchanged, the interior file is byte-identical, the new materials point '
    'at the right maps, and the six maps on your PC match the ones checked here pixel for pixel. The flight controls are set to neutral '
    'for these pictures only.'))
H = sum(b.size[1] for b in blocks) + 10; S = Image.new('RGB', (W, H), BG); y = 0
for b in blocks: S.paste(b, (0, y)); y += b.size[1]
S.save(OUT, quality=90); print(S.size)
