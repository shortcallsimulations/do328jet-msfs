# v7.2 comparison sheets: RH and LH ends, straight-on photo + UHQ photo vs the model from the same cameras (workbench, material colours)
import sys
from PIL import Image, ImageDraw, ImageFont
TAG = sys.argv[1]; OUTD = sys.argv[2]; RD = '/mnt/user-data/uploads/do328jet/blender/'
FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 24)
def lab(im, t, y):
    d = ImageDraw.Draw(im); w = d.textlength(t, font=FT); d.rectangle((8, y+8, 8+w+16, y+42), fill='black'); d.text((16, y+10), t, fill='white', font=FT)
def pair(photo, box, rend, l1, l2, W=860):
    a = Image.open(photo).convert('RGB').crop(box); b = Image.open(rend).convert('RGB').resize(a.size)
    s = W/a.width; a = a.resize((W, int(a.height*s))); b = b.resize((W, int(b.height*s)))
    im = Image.new('RGB', (W, a.height+b.height), 'white'); im.paste(a, (0, 0)); im.paste(b, (0, a.height)); lab(im, l1, 0); lab(im, l2, a.height); return im
def sheet(A, B, out):
    T = Image.new('RGB', (A.width+B.width+10, max(A.height, B.height)), 'white'); T.paste(A, (0, 0)); T.paste(B, (A.width+10, 0)); T.save(out, quality=88)
sheet(pair('gs3/gs_front.jpg', (1546, 400, 2576, 900), RD+'_wb_%s_front.png' % TAG, 'Photo: RH end', 'v7.2 model: RH end'),
      pair('uhq2/uhq_undist_half.jpg', (1851, 554, 2910, 1052), RD+'_wb_%s_uhq.png' % TAG, 'UHQ photo: RH end', 'v7.2 model: same camera'), OUTD+'/v72_compare_rh_end.jpg')
sheet(pair('gs3/gs_front.jpg', (0, 400, 1030, 900), RD+'_wb_%s_frontL.png' % TAG, 'Photo: LH end', 'v7.2 model: LH end'),
      pair('uhq2/uhq_undist_half.jpg', (0, 554, 1059, 1052), RD+'_wb_%s_uhqL.png' % TAG, 'UHQ photo: LH end', 'v7.2 model: same camera'), OUTD+'/v72_compare_lh_end.jpg')
