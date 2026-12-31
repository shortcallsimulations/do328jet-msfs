import sys; sys.path.insert(0, 'jn')
import sheet as SH
from PIL import Image
def tile(k, tag, box, w):
    ph = Image.open(SH.PHOTO[k]).convert('RGB').crop(box)
    name = ('p14_lift' if (k == 'p14' and tag == 'jn0') else '%s_%s' % (k, tag))
    r = Image.open('/mnt/user-data/uploads/do328jet/blender/review/cr/%s_mat.png' % name).convert('RGB'); s = SH.SCALE[k]
    r = r.crop([int(round(b*s)) for b in box]).resize(ph.size, Image.LANCZOS)
    h = int(ph.height*w/ph.width)
    return ph.resize((w, h), Image.LANCZOS), r.resize((w, h), Image.LANCZOS)
SH.tile = tile
def run(tags, out, title, w=520, side='L'):
    if side == 'L':
        rows = [('gsf', [0, 430, 820, 830], tags, 'gs_front - LH'), ('blue', [15, 225, 440, 430], tags, 'blue - LH'),
                ('lg', [0, 330, 650, 640], tags, 'light-grey - LH'), ('capt', [150, 100, 400, 225], tags, 'captain side - LH'),
                ('p14', [0, 430, 330, 600], tags, 'straight-on - LH')]
    else:
        rows = [('gsf', [1756, 430, 2576, 830], tags, 'gs_front - RH'), ('blue', [790, 225, 1206, 430], tags, 'blue - RH'),
                ('lg', [1654, 330, 2304, 640], tags, 'light-grey - RH'), ('p14', [1170, 430, 1500, 600], tags, 'straight-on - RH')]
    SH.sheet(rows, ['photo'] + [t for t in tags], out, w=w, title=title)
if __name__ == '__main__':
    run(sys.argv[1].split(','), sys.argv[2], sys.argv[3], side=sys.argv[4] if len(sys.argv) > 4 else 'L')
