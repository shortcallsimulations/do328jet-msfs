import sys, json
sys.path.insert(0, 'jn'); from cams import PHOTO, CAMS
from PIL import Image, ImageDraw, ImageFont
SCALE = {'blue': 1, 'capt': 2, 'uhq': 0.5, 'lg': 0.5, 'gsf': 0.5, 'p14': 1}
RND = '/mnt/user-data/uploads/do328jet/blender/review/cr/%s_%s_mat.png'
RNAME = {'p14': 'p14_lift'}
try: FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20); FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 16)
except Exception: FONT = FS = None
def tile(k, tag, box, w):
    ph = Image.open(PHOTO[k]).convert('RGB').crop(box)
    rn = RND % (k, tag) if k != 'p14' or tag != 'jn0' else RND.replace('%s_%s', 'p14_lift') 
    r = Image.open(rn).convert('RGB'); s = SCALE[k]
    r = r.crop([int(round(b*s)) for b in box]).resize(ph.size, Image.LANCZOS)
    h = int(ph.height*w/ph.width)
    return ph.resize((w, h), Image.LANCZOS), r.resize((w, h), Image.LANCZOS)
def sheet(rows, cols_titles, out, w=700, title=''):
    tiles = [[tile(k, tag, box, w) for tag in tags] for (k, box, tags, lab) in rows]
    H = 40 + sum(t[0][0].height + 30 for t in tiles); ncol = 1 + len(rows[0][2])
    im = Image.new('RGB', (ncol*w + (ncol+1)*8, H), (255, 255, 255)); d = ImageDraw.Draw(im)
    d.text((8, 8), title, fill=(0, 0, 0), font=FONT)
    y = 40
    for (k, box, tags, lab), tl in zip(rows, tiles):
        d.text((8, y+4), lab, fill=(0, 0, 0), font=FS)
        for j, t in enumerate(cols_titles[1:], 1): d.text((8+j*(w+8)+8, y+4), t, fill=(60, 60, 60), font=FS)
        y += 26
        im.paste(tl[0][0], (8, y))
        for j, (p, r) in enumerate(tl): im.paste(r, (8+(j+1)*(w+8), y))
        y += tl[0][0].height + 4
    im.save(out, quality=90)
if __name__ == '__main__':
    rows = [('gsf', [0, 430, 820, 830], ['jn0'], 'gs_front photo - LH glareshield end / post'),
            ('lg', [0, 330, 650, 640], ['jn0'], 'light-grey cockpit photo - LH'),
            ('blue', [15, 225, 440, 430], ['jn0'], 'blue cockpit photo - LH'),
            ('capt', [150, 100, 400, 225], ['jn0'], 'captain side (your trace photo) - LH'),
            ('p14', [0, 430, 330, 600], ['jn0'], 'new straight-on panel photo - LH'),
            ('gsf', [1756, 430, 2576, 830], ['jn0'], 'gs_front photo - RH'),
            ('blue', [790, 225, 1206, 430], ['jn0'], 'blue cockpit photo - RH')]
    sheet(rows, ['photo', 'model now (lift on new nose)'], '/mnt/user-data/outputs/cr_review/jn0_junction_now.jpg', w=640,
          title='Glareshield / A-post junction - photos vs model as it stands (review build, nothing applied)')
