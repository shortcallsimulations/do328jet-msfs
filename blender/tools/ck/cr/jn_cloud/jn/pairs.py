from PIL import Image
P = {'blue': '/home/claude/do328/ref_new/front_blue_hires.jpg', 'capt': '/home/claude/do328/ref_new/capt_side_day.jpg', 'uhq': '/home/claude/do328/photosolve/uhq2/uhq_undist_half.jpg',
     'lg': '/home/claude/do328/refphotos_v060/cockpit_front_lightgrey.jpg', 'gsf': '/home/claude/do328/photosolve/gs3/gs_front.jpg', 'p14': '/home/claude/do328/ns/ph/p14_panel_straight.jpg'}
R = '/mnt/user-data/uploads/do328jet/blender/review/cr/%s_%s_mat.png'
def pair(k, tag, box=None, width=1400, out=None):
    ph = Image.open(P[k]).convert('RGB'); r = Image.open(R % (k, tag)).convert('RGB'); ph = ph.resize(r.size, Image.LANCZOS)
    if box: ph = ph.crop(box); r = r.crop(box)
    s = width/ph.width; ph = ph.resize((width, int(ph.height*s)), Image.LANCZOS); r = r.resize((width, int(r.height*s)), Image.LANCZOS)
    im = Image.new('RGB', (width, ph.height*2+6), (255, 255, 255)); im.paste(ph, (0, 0)); im.paste(r, (0, ph.height+6)); im.save(out or 'jn/%s_%s_pair.jpg' % (k, tag), quality=88)
if __name__ == '__main__':
    import sys
    for k in sys.argv[2].split(','): pair(k, sys.argv[1], width=900)
