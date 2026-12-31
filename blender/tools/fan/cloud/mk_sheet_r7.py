import numpy as np
from PIL import Image, ImageDraw, ImageFont
F = '/usr/share/fonts/opentype/inter/Inter-%s.otf'
f_t = ImageFont.truetype(F % 'SemiBold', 44); f_h = ImageFont.truetype(F % 'SemiBold', 28); f_b = ImageFont.truetype(F % 'Regular', 23)
BG = (246, 246, 244); INK = (28, 28, 30); MUT = (100, 100, 105)
def lift(im):   # same exposure lift on both columns (the fan sits deep in the inlet; EEVEE renders it dark)
    a = np.asarray(im.convert('RGB')).astype(float) / 255; a = np.clip(a * 2.2, 0, 1) ** (1 / 1.15); return Image.fromarray((a * 255).astype(np.uint8))
W = 2400; TW, TH = 1150, 647
views = [('lh', 'Left fan from 3 m in front'), ('close', 'Spinner and blade roots'), ('blade', 'Blades close up'), ('r', 'Right fan')]
H = 150 + len(views) * (TH + 50) + 760; S = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(S)
d.text((60, 40), 'DO328JET fan repaint at the new UV density (v1.71 candidate): review, nothing deployed', font=f_t, fill=INK)
d.text((60, 100), 'Left: shipped v1.70 (old paint carried over, upsampled). Right: Painter re-bake + repaint at 26 px/cm. Both renders brightened the same way.', font=f_b, fill=MUT)
y = 150
for v, cap in views:
    for k, t in enumerate(('v170', 'r7')):
        x = 60 + k * (TW + 40); S.paste(lift(Image.open('rend/%s_%s.png' % (t, v))).resize((TW, TH), Image.LANCZOS), (x, y))
    d.text((60, y + TH + 8), cap, font=f_b, fill=MUT); y += TH + 50
d.text((60, y), 'One blade side in the texture (left pair: ambient occlusion; right pair: colour x AO)', font=f_h, fill=INK); y += 46
crops = [Image.open('crop_blade_front_%s_%s.png' % (k, c)) for c in ('ao', 'albdao') for k in ('r1c', 'r7')]
x = 60; labs = ['AO v1.70', 'AO repaint', 'Colour v1.70', 'Colour repaint']
for im, lb in zip(crops, labs):
    im = im.resize((int(im.size[0] * 0.92), int(im.size[1] * 0.92))); S.paste(im, (x, y)); d.text((x, y + im.size[1] + 6), lb, font=f_b, fill=MUT); x += im.size[0] + 30
nx = x + 20; notes = ['Same colours and wear as today (colour within 1 level on', 'average); the blade shadows, edges and the hub rim are now',
                      'baked at the new density instead of upsampled.', '', 'Only the fan texels change: the rest of the engine sheet', 'is byte-identical to v1.70.',
                      '', 'Textures only, no model change (v1.71).']
for i, t in enumerate(notes): d.text((nx, y + 10 + i * 34), t, font=f_b, fill=INK)
S = S.crop((0, 0, W, y + 700)); S.save('/mnt/user-data/outputs/fan_repaint_r7.jpg', quality=88); print(S.size)
