# photo vs render comparison tiles (same crop boxes in both); usage: cmp.py TAG out_prefix
import sys
from PIL import Image, ImageDraw, ImageFont
TAG = sys.argv[1]; OUTP = sys.argv[2]; RD = '/mnt/user-data/uploads/do328jet/blender/'
try: FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 26)
except Exception: FT = ImageFont.load_default()
def tile(photo, render, box, lab1, lab2, W=880):
    a = Image.open(photo).convert('RGB').crop(box); b = Image.open(render).convert('RGB').crop(box)
    s = W/a.width; a = a.resize((W, int(a.height*s))); b = b.resize((W, int(b.height*s)))
    im = Image.new('RGB', (W, a.height+b.height), 'white'); im.paste(a, (0, 0)); im.paste(b, (0, a.height)); d = ImageDraw.Draw(im)
    for y, t in ((0, lab1), (a.height, lab2)):
        w = d.textlength(t, font=FT); d.rectangle((8, y+8, 8+w+16, y+44), fill='black'); d.text((16, y+11), t, fill='white', font=FT)
    return im
jobs = {
  'rh_front': ('gs3/gs_front.jpg', RD+'_cr_%s_front.png' % TAG, (1550, 400, 2576, 900), 'Photo: RH end', 'v7.2: RH end'),
  'lh_front': ('gs3/gs_front.jpg', RD+'_cr_%s_front.png' % TAG, (0, 400, 1026, 900), 'Photo: LH end', 'v7.2: LH end'),
  'rh_uhq': ('uhq2/uhq_undist_half.jpg', RD+'_cr_%s_uhq.png' % TAG, (1850, 560, 2910, 1060), 'UHQ photo: RH end', 'v7.2: RH end, same camera'),
}
for k, (p, r, box, l1, l2) in jobs.items():
    tile(p, r, box, l1, l2).save('%s_%s.jpg' % (OUTP, k), quality=88)
print('ok')
