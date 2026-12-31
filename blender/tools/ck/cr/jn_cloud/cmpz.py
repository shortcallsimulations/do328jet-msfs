import sys
from PIL import Image
from cams import CAMS, PHOTO
R = '/mnt/user-data/uploads/do328jet/blender/review/cr/%s_%s_mat.png'
B = {'gsf': [180, 540, 1000, 720], 'lg': [130, 400, 700, 560], 'uhq': [560, 660, 1150, 830], 'p14': [0, 495, 440, 600], 'blue': [150, 250, 470, 380]}
def run(tags, out, keys=None, w=440):
    rows = []
    for k in (keys or B):
        b = B[k]; c = CAMS[k]; ph = Image.open(PHOTO[k]).convert('RGB').resize((c['W'], c['H'])).crop(b)
        tiles = [ph]+[Image.open(R % (k, t)).convert('RGB').resize((c['W'], c['H'])).crop(b) for t in tags]
        h = int(ph.height*w/ph.width); rows.append([t.resize((w, h), Image.LANCZOS) for t in tiles])
    n = len(rows[0]); o = Image.new('RGB', (n*(w+10), sum(r[0].height+10 for r in rows)), (255, 255, 255)); y = 0
    for r in rows:
        for i, t in enumerate(r): o.paste(t, (i*(w+10), y))
        y += r[0].height+10
    o.save(out, quality=88)
if __name__ == '__main__':
    run(sys.argv[1].split(','), sys.argv[2])
