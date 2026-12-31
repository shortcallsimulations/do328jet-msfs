# photo vs workbench (border-cropped) comparison: cmp_wb.py TAG out
import sys
from PIL import Image, ImageDraw, ImageFont
TAG, OUT = sys.argv[1], sys.argv[2]; RD = '/mnt/user-data/uploads/do328jet/blender/'
FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 24)
def lab(im, t, y):
    d = ImageDraw.Draw(im); w = d.textlength(t, font=FT); d.rectangle((8, y+8, 8+w+16, y+42), fill='black'); d.text((16, y+10), t, fill='white', font=FT)
def pair(photo, box, rend, l1, l2, W=860):
    a = Image.open(photo).convert('RGB').crop(box); b = Image.open(rend).convert('RGB').resize(a.size)
    s = W/a.width; a = a.resize((W, int(a.height*s))); b = b.resize((W, int(b.height*s)))
    im = Image.new('RGB', (W, a.height+b.height), 'white'); im.paste(a, (0, 0)); im.paste(b, (0, a.height)); lab(im, l1, 0); lab(im, l2, a.height); return im
A = pair('gs3/gs_front.jpg', (1546, 400, 2576, 900), RD+'_wb_%s_front.png' % TAG, 'Photo: RH end', 'v7.2 model: RH end')
B = pair('uhq2/uhq_undist_half.jpg', (1851, 554, 2910, 1052), RD+'_wb_%s_uhq.png' % TAG, 'UHQ photo: RH end', 'v7.2 model: same camera')
T = Image.new('RGB', (A.width+B.width+10, max(A.height, B.height)), 'white'); T.paste(A, (0, 0)); T.paste(B, (A.width+10, 0)); T.save(OUT, quality=88)
