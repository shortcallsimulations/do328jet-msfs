import sys, json, numpy as np
sys.path.insert(0, '/home/claude/do328/ns'); from geo import *
from PIL import Image, ImageDraw
from scipy import ndimage
def load_cam(name):
    c = json.load(open('/home/claude/do328/ns/cams/%s.json' % name)); return Cam(c['p'], c['W'], c['H'])
def sil_mask(render_png, cam):
    im = np.asarray(Image.open(render_png).convert('RGBA')).astype(float)
    a = im[..., 3] > 127
    aw = warp(a.astype(np.uint8), cam) > 0
    rgb = warp(im[..., :3], cam)
    return aw, rgb
def edge(mask):
    return mask & ~ndimage.binary_erosion(mask)
def overlay(photo, render_png, cam, out, blend=0.0, col=(255, 0, 0), extra=None):
    P = np.asarray(Image.open(photo).convert('RGB')).astype(float)
    m, rgb = sil_mask(render_png, cam)
    O = P.copy()
    if blend > 0: O[m] = O[m]*(1-blend)+rgb[m]*blend
    e = ndimage.binary_dilation(edge(m), iterations=1)
    O[e] = col
    Image.fromarray(O.clip(0, 255).astype(np.uint8)).save(out, quality=92)
    return m
if __name__ == '__main__':
    overlay(*sys.argv[1:3], load_cam(sys.argv[3]), sys.argv[4], float(sys.argv[5]) if len(sys.argv) > 5 else 0.0)
