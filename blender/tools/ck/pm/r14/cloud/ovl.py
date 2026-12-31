import json, sys
from PIL import Image, ImageDraw
S = json.load(open('bp_segs.json')); J = json.load(open('jn_cams_p.json'))
def boundaries(s):
    """y of every object change; tag rail lower edge and glass top"""
    gl = next((y for y, nm, l in s if nm == 'GLASS_Cockpit'), None)
    ri = [i for i, (y, nm, l) in enumerate(s) if nm and 'VisorRail' in nm]
    rl = s[ri[-1]+1][0] if ri else None; rt = s[ri[0]][0] if ri else None
    return gl, rl, rt
def ovl(cam, box, sc, out):
    im = Image.open(J[cam]['photo']).convert('RGB').crop(box); W, H = im.size; im = im.resize((int(W*sc), int(H*sc)), Image.LANCZOS); d = ImageDraw.Draw(im)
    pts = {'g': [], 'r': [], 't': []}
    for xs, s in S[cam].items():
        x = int(xs); gl, rl, rt = boundaries(s)
        for k, v in (('g', gl), ('r', rl), ('t', rt)):
            if v is not None and box[0] <= x <= box[2]: pts[k].append(((x-box[0])*sc, (v-box[1])*sc))
    for k, col in (('g', (255, 0, 0)), ('r', (0, 200, 255)), ('t', (0, 200, 255))):
        P = sorted(pts[k])
        for a, b in zip(P, P[1:]):
            if abs(a[0]-b[0]) <= 20*sc+1: d.line([a, b], fill=col, width=2)
    for x in range((box[0]//20+1)*20, box[2], 20):
        X = (x-box[0])*sc; d.line([(X, 0), (X, 5)], fill=(255, 255, 0))
        if x % 100 == 0: d.text((X+1, 6), str(x), fill=(255, 255, 0))
    for y in range((box[1]//10+1)*10, box[3], 10):
        Y = (y-box[1])*sc; d.line([(0, Y), (5, Y)], fill=(255, 255, 0))
        if y % 50 == 0: d.text((7, Y-5), str(y), fill=(255, 255, 0))
    im.save(out, quality=92)
if __name__ == '__main__':
    ovl('blue', (90, 0, 600, 160), 2.5, 'blue_L_ovl.jpg'); ovl('blue', (620, 0, 1130, 160), 2.5, 'blue_R_ovl.jpg')
