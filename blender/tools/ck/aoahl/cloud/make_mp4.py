# AOA vane / LH Type III hatch review MP4s from the r3 frames (frames hold through the last one for 1 s; labels burnt in)
import sys, os, glob, subprocess, shutil
from PIL import Image, ImageDraw, ImageFont
SRC = sys.argv[1]; OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'
def lab(im, t, sub):
    d = ImageDraw.Draw(im); f = ImageFont.truetype(FB, 26); f2 = ImageFont.truetype(FB, 20)
    w = int(max(d.textlength(t, font=f), d.textlength(sub, font=f2))) + 20
    d.rectangle([0, 0, w, 62], fill=(0, 0, 0)); d.text((10, 4), t, font=f, fill=(255, 220, 0)); d.text((10, 34), sub, font=f2, fill=(235, 235, 235))
    return im
def seq(prefix, title, subfn, fps, out):
    fs = sorted(glob.glob(os.path.join(SRC, prefix + '*.jpg')))
    tmp = '/tmp/claude-0/b/mp4_' + prefix; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    k = 0
    for i, f in enumerate(fs):
        fr = int(f[-7:-4]); im = Image.open(f).convert('RGB'); im = lab(im, title, subfn(fr))
        reps = 1 if i < len(fs) - 1 else fps
        for _ in range(reps): im.save(os.path.join(tmp, '%04d.jpg' % k), quality=92); k += 1
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(tmp, '%04d.jpg'), '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2',
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', out], check=True)
    print(out, len(fs), 'frames')
def hatch_sub(f):
    ph = ('closed' if f < 4 else 'handle pulled, off the seal' if f < 12 else 'top tilts in 12 deg' if f < 40 else 'lifted 30 mm' if f < 55
          else 'pulled in 0.45 m' if f <= 80 else 'removed (thrown out)')
    return 'clip hatch_typeiii_l  frame %d  -  %s' % (f, ph)
seq('r3_hatch_in_f', 'LH Type III exit - from the aisle (L08 4 cm aft)', hatch_sub, 6, os.path.join(OUT, 'aoahl_hatch_inside.mp4'))
seq('r3_hatch_out_f', 'LH Type III exit - outside', hatch_sub, 6, os.path.join(OUT, 'aoahl_hatch_outside.mp4'))
seq('r3_aoa_l_f', 'AOA vane LH - sweep -40 .. +40 deg', lambda f: 'clip aoa_l  frame %d  =  vane %+d deg (tail up = +)' % (f, round((f - 50) / 50 * 40)), 5,
    os.path.join(OUT, 'aoahl_aoa_vane.mp4'))
