import sys, numpy as np
sys.path.insert(0, 'jn'); from cams import PHOTO, CAMS
from PIL import Image, ImageDraw
SC = {'blue': 1, 'capt': 2, 'uhq': 0.5, 'lg': 0.5, 'gsf': 0.5, 'p14': 1}
def edges(p, size):
    idi = np.asarray(Image.open(p).convert('RGB').resize(size, Image.NEAREST)).astype(int)
    d1 = np.abs(idi[:, 1:]-idi[:, :-1]).sum(2); d2 = np.abs(idi[1:, :]-idi[:-1, :]).sum(2)
    e = np.zeros(idi.shape[:2], bool); e[:, 1:] |= d1 > 60; e[1:, :] |= d2 > 60; return e
def ov(k, tag, box, w, out):
    ph = Image.open(PHOTO[k]).convert('RGB'); W, H = ph.size
    a = np.asarray(ph).astype(float)
    e = edges('/mnt/user-data/uploads/do328jet/blender/review/cr/%s_%s_id.png' % (k, tag), (W, H))
    b = a.copy(); b[e] = [255, 0, 0]
    A = Image.fromarray(a.astype(np.uint8)).crop(box); B = Image.fromarray(b.astype(np.uint8)).crop(box)
    s = w/A.width; A = A.resize((w, int(A.height*s)), Image.LANCZOS); B = B.resize((w, int(B.height*s)), Image.NEAREST)
    im = Image.new('RGB', (w, A.height*2+4), (255, 255, 255)); im.paste(A, (0, 0)); im.paste(B, (0, A.height+4)); im.save(out)
if __name__ == '__main__':
    tag = sys.argv[1]
    for k, box in (('blue', (40, 250, 320, 420)), ('gsf', (0, 480, 760, 820)), ('lg', (0, 380, 600, 660)), ('uhq', (150, 620, 1000, 1000))):
        ov(k, tag, box, 1000, 'jn/eo_%s_%s.jpg' % (k, tag))
