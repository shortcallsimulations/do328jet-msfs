# registration study step 1: model windshield glass outlines (cockpit_geom WS, both panes) drawn into the two panel-solved photos
import numpy as np, json, sys
from PIL import Image, ImageDraw
exec(open('gs3/oh_tri2.py').read().split("d=json.load(open('gs3/overhang_px.json'))")[0])
def ws_y(x, z): return 2.770+0.869262*(x-0.06)+1.078460*(z-2.836)
WS = [(0.06, 2.836), (0.8243, 2.8674), (0.6216, 3.2641), (0.06, 3.2378)]
def outline(side, n=60):
    pts = []
    for i in range(4):
        p, q = WS[i], WS[(i+1) % 4]
        for t in np.linspace(0, 1, n, endpoint=False):
            x = p[0]+(q[0]-p[0])*t; z = p[1]+(q[1]-p[1])*t; pts.append(np.array([side*x, ws_y(x, z), z]))
    return pts
def draw(c, cam, img, out, shift=(0, 0, 0), scale=1.0):
    im = Image.open(img).convert('RGB'); dr = ImageDraw.Draw(im)
    for side in (1, -1):
        P = [proj(cam, p-np.array(shift)) for p in outline(side)]
        P = [(q[0], q[1]-(corr[c][0]+corr[c][1]*(q[0]-cam['pp'][0]))) for q in P]
        dr.line(P+[P[0]], fill=(255, 0, 80), width=4)
    im.thumbnail((1600, 1600)); im.save(out)
if __name__ == '__main__':
    S = '/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/'
    draw('U', CU, 'uhq2/uhq_undist_half.jpg', S+'reg_uhq.jpg')
    draw('F', CF, 'gs3/gs_front.jpg', S+'reg_front.jpg')
