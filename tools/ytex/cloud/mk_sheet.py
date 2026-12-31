from PIL import Image, ImageDraw, ImageFont
import sys
D = '/mnt/user-data/uploads/do328jet/_stage/yoke/view_r1e/'
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22); f2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 17)
tiles = [('L_pilot_before', 'Captain yoke, pilot view - BEFORE (flat colours)'), ('L_pilot_after', 'AFTER - YOKE texture set r1'),
         ('L_head_before', 'Captain switch head - BEFORE'), ('L_head_after', 'AFTER - legends DN / UP / TCS / AP / IC / XMT'),
         ('R_head_after', 'F/O switch head (mirrored layout, text reads normally)'), ('L_inboard_after', 'Inboard horn: orange button, red centre; edge chips'),
         ('L_pad_after', 'Centre pad: glossier royal blue, fine scratches'), ('pair_after', 'Both yokes + columns (navy)')]
W, H = 700, 500; top = 120
S = Image.new('RGB', (2 * W + 30, top + 4 * (H + 40) + 10), (24, 26, 30)); d = ImageDraw.Draw(S)
d.text((15, 12), 'DO328JET - yoke detail + texture pass r1 (review, our renders only)', font=F, fill=(235, 235, 235))
d.text((15, 46), 'New 4K texture set YOKE on both control wheels, columns and stick-shaker covers. Deep satin navy cast paint, glossy centre pad,', font=f2, fill=(200, 200, 200))
d.text((15, 70), 'light edge wear, black switch module, yellow-chromate screws, AP button blue ring, white legends. No geometry changes.', font=f2, fill=(200, 200, 200))
d.text((15, 94), 'Preview renderer (Blender EEVEE, bright daylight) - the sim will look darker / softer.', font=f2, fill=(160, 160, 160))
for i, (k, cap) in enumerate(tiles):
    r, c = divmod(i, 2); x = 10 + c * (W + 10); y = top + r * (H + 40)
    im = Image.open(D + 'yktex_%s.png' % k).convert('RGB').resize((W, H), Image.LANCZOS); S.paste(im, (x, y + 30))
    d.text((x, y + 4), cap, font=f2, fill=(230, 230, 230))
S.save(sys.argv[1], quality=88); print(S.size)
