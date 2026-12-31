# r18 visor review sheet (model renders only)
import sys; sys.path.insert(0, '/home/claude/do328/pm/sheets')
from sh import *
from PIL import Image
U = '/mnt/user-data/uploads/do328jet/blender/review/pm/r18/'
def im(n): return Image.open(U + n + '_full_ev.png').convert('RGB')
def row(names, tags, crop=None):
    k = len(names); w = (W - 8 * (k - 1)) // k; parts = []
    for n, t in zip(names, tags):
        x = im(n)
        if crop: x = x.crop(crop)
        x = x.resize((w, int(x.height * w / x.width)), Image.LANCZOS); parts.append(tag(x, t))
    h = max(p.height for p in parts); o = Image.new('RGB', (W, h), BG)
    for i, p in enumerate(parts): o.paste(p, (i * (w + 8), 0))
    return o
def big(n, t, crop=None):
    x = im(n)
    if crop: x = x.crop(crop)
    x, _ = fit(x); return tag(x, t)
r1 = row(['eyeL_f000', 'eyeL_f040', 'eyeL_f100'], ['1 STOWED', '2 WINDSHIELD', '3 SIDE'], crop=(0, 0, 1400, 1000))
r2 = row(['mechL_f000', 'mechL_f040'], ['1 stowed', '2 down at windshield'])
r3 = row(['mechL_f070', 'mechL_f100'], ['swinging (drag on)', '3 down at side window'])
r4 = row(['eyeR_f000', 'eyeR_f040', 'eyeR_f100'], ['F/O 1', 'F/O 2', 'F/O 3'])
T = [(1, 'Starts every flight stowed: flipped up against the ceiling above the windshield, on a hinge rod hanging from a small carriage in the visor rail at the A-post corner.', GRN),
     (2, 'Drag it down and it hangs in front of the upper windshield, parallel to the glass.', GRN),
     (3, 'Keep dragging and it swings round the corner on its pivot to the side window. On the way it passes about 7 cm in front of your eye.', GRN),
     (None, 'Click (without dragging) steps it: stowed -> windshield -> side -> stowed. The mouse wheel moves it in small steps. Same on the F/O side. Nothing touches: at least 15 mm clearance all the way. How the drag feels can only be judged in the sim. Built in a copy, not deployed yet.', YEL)]
out = stack([header('Sun visors: click and drag', 'Pilot-eye views (top), the mechanism from behind (middle), F/O side (bottom).'), r1, r2, r3, r4, textblock(T, title='How it works')])
out.save('/mnt/user-data/outputs/pm_audit/11_r18_visors.jpg', quality=84); print(out.size)
