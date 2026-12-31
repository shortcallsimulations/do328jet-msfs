import sys, json, numpy as np
sys.path.insert(0, 'jn'); from cams import PHOTO, CAMS, proj
from PIL import Image, ImageDraw, ImageFont
E0 = np.array([0.834, 3.479, 2.847]); nW = np.array([-0.5057, 0.5831, -0.6358]); nW /= np.linalg.norm(nW)
def zb(x): return 2.836+0.0142*(abs(x)-0.06)
def gp(x, z, off=0.0):
    y = E0[1]-(nW[0]*(x-E0[0])+nW[2]*(z-E0[2]))/nW[1]; return np.array([x, y, z])-off*nW   # off>0 -> into the cabin (nW points... sign check below)
COL = [(255, 0, 0), (255, 140, 0), (255, 255, 0), (0, 255, 0), (0, 255, 255), (0, 120, 255), (255, 0, 255)]
def draw(k, box, s, out, dzs=(0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06), xs=np.arange(0.40, 0.86, 0.005), tick=0.05):
    im = Image.open(PHOTO[k]).convert('RGB').crop(box); im = im.resize((int(im.width*s), int(im.height*s)), Image.LANCZOS); d = ImageDraw.Draw(im)
    for j, dz in enumerate(dzs):
        P = np.array([gp(x, zb(x)+dz) for x in xs]); uv = (proj(k, P)-[box[0], box[1]])*s
        d.line([tuple(p) for p in uv], fill=COL[j], width=1)
        for x in np.arange(0.45, 0.86, tick):
            q = (proj(k, gp(x, zb(x)+dz)[None])[0]-[box[0], box[1]])*s
            if j == 0: d.text((q[0]-8, q[1]+3), '%.2f' % x, fill=(255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0))
    for j, dz in enumerate(dzs): d.text((6, 6+14*j), '+%d cm' % round(dz*100), fill=COL[j], stroke_width=1, stroke_fill=(0, 0, 0))
    im.save(out)
if __name__ == '__main__':
    draw('gsf', [0, 470, 760, 700], 1.5, 'jn/gl_gsf.png')
    draw('blue', [100, 250, 420, 360], 3.0, 'jn/gl_blue.png')
    draw('lg', [0, 330, 560, 520], 1.8, 'jn/gl_lg.png')
