import sys, numpy as np
sys.path.insert(0, 'jn'); from cams import PHOTO, CAMS
from PIL import Image
SC = {'blue': 1, 'capt': 2, 'uhq': 0.5, 'lg': 0.5, 'gsf': 0.5}
def edges(p, size):
    idi = np.asarray(Image.open(p).convert('RGB').resize(size, Image.NEAREST)).astype(int)
    d1 = np.abs(idi[:, 1:]-idi[:, :-1]).sum(2); d2 = np.abs(idi[1:, :]-idi[:-1, :]).sum(2)
    e = np.zeros(idi.shape[:2], bool); e[:, 1:] |= d1 > 60; e[1:, :] |= d2 > 60; return e
def ov(k, out, tags=('af00', 'af05'), cols=((255, 40, 40), (40, 255, 40)), box=None, w=1200):
    ph = Image.open(PHOTO[k]).convert('RGB'); W, H = ph.size
    a = np.asarray(ph).astype(float)*0.8
    for t, c in zip(tags, cols):
        e = edges('/mnt/user-data/uploads/do328jet/blender/review/cr/af/%s_%s_id.png' % (k, t), (W, H)); a[e] = c
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    if box: im = im.crop(box)
    im = im.resize((w, int(im.height*w/im.width)), Image.LANCZOS); im.save(out)
if __name__ == '__main__':
    for k in sys.argv[1].split(','): ov(k, 'jn/af_%s.jpg' % k)
