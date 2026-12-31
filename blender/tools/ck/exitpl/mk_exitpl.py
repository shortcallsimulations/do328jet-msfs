# DO328_EXIT_PL_ALBD.PNG - Type III exit placards as one texture (2048 x 2048), after the author's 328JET photo p64 (RH forward exit):
#   A  x 0-159      EXIT strip (raised bar on the frame): red EXIT, letters stacked upright
#   B  x 192-431    pictogram strip: 4 opening steps (cover + handle / pull handle / lift the hatch out / climb out)
#   C  x 512-1023, y 0-356     EMERGENCY EXIT WEIGHT 30.2 LBS / 13.7 KG
#   D  x 512-1279, y 400-783   REMOVE COVER AND PULL HANDLE (handle-cover placard; the cover plate's face, top third blank)
from PIL import Image, ImageDraw, ImageFont
W = 2048
BG = (236, 233, 222); RED = (176, 28, 30); BLK = (28, 28, 28); GRY = (120, 120, 120); ORA = (232, 140, 40); YEL = (226, 190, 70); WHT = (248, 247, 242)
FB = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'; FR = '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'
img = Image.new('RGB', (W, W), BG); d = ImageDraw.Draw(img)
def ctext(x0, x1, y, s, font, fill):
    w = d.textlength(s, font=font); d.text(((x0 + x1) / 2 - w / 2, y), s, font=font, fill=fill)
# ---- A: EXIT strip
fA = ImageFont.truetype(FB, 190)
y = 330
for ch in 'EXIT':
    ctext(0, 160, y, ch, fA, RED); y += 215
# ---- B: pictograms (4 tiles, top 78 % of the strip)
x0, x1 = 192, 432; tw = x1 - x0
tiles = []
ty = 60; th = 330; gap = 40
for k in range(4):
    tiles.append((x0 + 14, ty, x1 - 14, ty + th)); ty += th + gap
for (a, b, c, e) in tiles:
    d.rectangle((a, b, c, e), fill=WHT, outline=GRY, width=5)
def hatch(a, b, c, e, fill=None, out=BLK):
    d.rounded_rectangle((a, b, c, e), radius=18, outline=out, width=6, fill=fill)
# 1: cover over the handle, handle red/yellow, arrow down
a, b, c, e = tiles[0]; hatch(a + 40, b + 40, c - 40, e - 30)
d.rectangle((a + 70, b + 60, c - 70, b + 120), fill=YEL, outline=BLK, width=4)
d.rectangle((a + 90, b + 75, c - 90, b + 100), fill=RED)
d.ellipse((a + 95, b + 170, c - 95, b + 240), outline=BLK, width=5)
d.polygon([(c - 70, b + 140), (c - 40, b + 140), (c - 55, b + 175)], fill=RED)
# 2: hand pulls the handle, hatch top tilts in
a, b, c, e = tiles[1]; hatch(a + 40, b + 70, c - 40, e - 30)
d.rectangle((a + 70, b + 85, c - 70, b + 125), fill=YEL, outline=BLK, width=4)
d.ellipse((a + 60, b + 20, a + 130, b + 90), fill=WHT, outline=BLK, width=5)          # hand
d.line([(a + 95, b + 55), (a + 110, b + 105)], fill=BLK, width=6)
d.line([(c - 60, b + 40), (c - 60, b + 120)], fill=RED, width=8); d.polygon([(c - 75, b + 115), (c - 45, b + 115), (c - 60, b + 140)], fill=RED)
# 3: hatch (orange) lifted out by a figure
a, b, c, e = tiles[2]
d.ellipse((a + 60, b + 30, a + 110, b + 80), fill=BLK)                               # head
d.line([(a + 85, b + 80), (a + 85, b + 220)], fill=BLK, width=12)
d.line([(a + 85, b + 220), (a + 60, e - 30)], fill=BLK, width=10); d.line([(a + 85, b + 220), (a + 115, e - 30)], fill=BLK, width=10)
d.line([(a + 85, b + 110), (c - 70, b + 130)], fill=BLK, width=9)
d.rounded_rectangle((c - 105, b + 70, c - 30, b + 230), radius=14, fill=ORA, outline=BLK, width=5)
# 4: climb out through the opening
a, b, c, e = tiles[3]; hatch(a + 30, b + 40, c - 30, e - 30)
d.ellipse((a + 110, b + 80, a + 155, b + 125), fill=BLK)
d.line([(a + 130, b + 125), (a + 95, b + 210)], fill=BLK, width=12)
d.line([(a + 95, b + 210), (a + 50, e - 50)], fill=BLK, width=10); d.line([(a + 95, b + 210), (a + 150, b + 250)], fill=BLK, width=10)
d.line([(a + 120, b + 150), (c - 50, b + 120)], fill=BLK, width=9)
# ---- C: weight placard
d.rectangle((512, 0, 1023, 356), fill=WHT, outline=BLK, width=8)
fC1 = ImageFont.truetype(FR, 54); fC2 = ImageFont.truetype(FB, 54)
ctext(512, 1024, 40, 'EMERGENCY EXIT', fC1, BLK); ctext(512, 1024, 115, 'WEIGHT', fC1, BLK); ctext(512, 1024, 225, '30.2 LBS / 13.7 KG', fC2, BLK)
# ---- D: cover placard (region 768 x 384 = the cover plate's 2:1 face; top third blank - the red handle bar sits there)
d.rectangle((512, 400, 1279, 783), fill=WHT)
d.rounded_rectangle((540, 532, 1251, 775), radius=26, fill=WHT, outline=BLK, width=7)
fD = ImageFont.truetype(FB, 58)
ctext(512, 1280, 548, 'REMOVE COVER', fD, BLK); ctext(512, 1280, 620, 'AND', fD, BLK); ctext(512, 1280, 692, 'PULL HANDLE', fD, BLK)
img.save('DO328_EXIT_PL_ALBD.PNG'); print('ok')
