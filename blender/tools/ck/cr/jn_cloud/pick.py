import sys
from PIL import Image, ImageDraw
from cams import CAMS, PHOTO
def crop(k, u, v, half=40, scale=6, out=None):
    c = CAMS[k]; im = Image.open(PHOTO[k]).convert('RGB').resize((c['W'], c['H']))
    box = (int(u-half), int(v-half), int(u+half), int(v+half)); im = im.crop(box).resize((2*half*scale, 2*half*scale), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    for t in range(0, 2*half+1, 10):
        d.line([(t*scale, 0), (t*scale, 2*half*scale)], fill=(255, 0, 255) if t == half else (255, 255, 0), width=1)
        d.line([(0, t*scale), (2*half*scale, t*scale)], fill=(255, 0, 255) if t == half else (255, 255, 0), width=1)
    im.save(out or 'pk_%s.jpg' % k, quality=92)
if __name__ == '__main__':
    k, u, v = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); crop(k, u, v, out=sys.argv[4] if len(sys.argv) > 4 else None)
