import sys
from PIL import Image, ImageDraw, ImageFont
from cams import CAMS, PHOTO
def gc(k, box, scale=3, step=10, out=None):
    c = CAMS[k]; im = Image.open(PHOTO[k]).convert('RGB').resize((c['W'], c['H']))
    im = im.crop(box).resize((int((box[2]-box[0])*scale), int((box[3]-box[1])*scale)), Image.LANCZOS); d = ImageDraw.Draw(im)
    for u in range((box[0]//step+1)*step, box[2], step):
        X = (u-box[0])*scale; d.line([(X, 0), (X, im.height)], fill=(255, 255, 0) if u % 50 else (255, 0, 255), width=1)
        if u % 50 == 0: d.text((X+2, 2), str(u), fill=(255, 0, 255))
    for v in range((box[1]//step+1)*step, box[3], step):
        Y = (v-box[1])*scale; d.line([(0, Y), (im.width, Y)], fill=(255, 255, 0) if v % 50 else (255, 0, 255), width=1)
        if v % 50 == 0: d.text((2, Y+2), str(v), fill=(255, 0, 255))
    im.save(out or 'gc_%s.jpg' % k, quality=92)
if __name__ == '__main__':
    k = sys.argv[1]; box = [int(v) for v in sys.argv[2].split(',')]; gc(k, box, scale=float(sys.argv[3]) if len(sys.argv) > 3 else 3, out=sys.argv[4] if len(sys.argv) > 4 else None)
