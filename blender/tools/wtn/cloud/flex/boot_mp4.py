# v1.11 de-ice boots - boot-cycle review MP4: 3D renders (_v111_bootview.py, boot_seq_states.json) + a true-scale section of the
# inflating boot, real inflation timing (ANIM_LAG 200 %/s: 0.5 s up, 1.5 s held, 0.5 s down), the 8 s gaps between groups shortened.
#   python3 boot_mp4.py <gltf> <render_dir> <out.mp4>
import json, sys, os, subprocess, shutil
import numpy as np
GL, RD, MP4 = sys.argv[1], sys.argv[2], sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], GL, '/dev/null']
__file__ = os.path.join(HERE, 'boot_verify.py')
src = open(os.path.join(HERE, 'boot_sections.py')).read()
exec(src.split("Qg = {gi:")[0].split("GL, PNG, OJ = sys.argv[1], sys.argv[2], sys.argv[3]\n")[1].replace("sys.argv = [sys.argv[0], GL, '/dev/null']\n", ''))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont
FPS = 24; CW, CH = 1920, 1080
GROUPS = {1: ('OSW', 'outer wing boots, both sides', 'c1', 'WL5', 0, 8.00, 'wing', 'Outer wing  BL 8.00'),
          2: ('OSS', 'fin upper + LH stab inner + RH stab outer', 'c23', 'FU', 1, 4.00, 'tail', 'Fin upper  WL 6.50'),
          3: ('ISS', 'fin lower + LH stab outer + RH stab inner', 'c23', 'HLO', 0, 2.60, 'tail', 'LH stab outer  BL 2.60'),
          4: ('MSW', 'middle wing boots, both sides', 'c4', 'WL4', 0, 5.40, 'wing', 'Middle wing  BL 5.40'),
          5: ('ISW', 'inner wing boots, both sides', 'c5', 'WL1', 0, 2.10, 'wing', 'Inner wing  BL 2.10')}
Q100 = {g: lbs(mats({'wing_flex_l': 50, 'wing_flex_r': 50, 'boot_%d' % g: 100})) for g in GROUPS}
SEC = {}
def section_img(g, lvl):
    """true-scale section of group g's boot at inflation level lvl (0..12) -> PIL image 640 x 960 (cached)"""
    key = (g, lvl)
    if key in SEC: return SEC[key]
    _, _, _, pc, ax, c, sk, title = GROUPS[g]; fin = pc.startswith('F')
    Qf = P + (Q100[g] - P) * (lvl / 12.0)                  # the joint transforms are linear in the clip frame -> so are the positions
    tm = np.all(lab[T] == pc, axis=1)
    A0 = to2d(slice_tris(P[T[tm]], ax, c), fin); A1 = to2d(slice_tris(Qf[T[tm]], ax, c), fin); AS = to2d(slice_tris(SKIN[sk], ax, c), fin)
    fig = plt.figure(figsize=(6.4, 9.6), dpi=100); fig.patch.set_facecolor('#1e1f22'); a_ = fig.add_axes([0.14, 0.30, 0.82, 0.62])
    a_.set_facecolor('#26282c')
    nose = A0[..., 0].min(); cy = np.median(A0[..., 1])
    for s in AS: a_.plot(s[:, 0], s[:, 1], color='#7a7f87', lw=1.0)
    for s in A0: a_.plot(s[:, 0], s[:, 1], color='#e8eaed', lw=1.2, alpha=0.55)
    for s in A1: a_.plot(s[:, 0], s[:, 1], color='#4c9bff', lw=2.0)
    a_.set_xlim(nose - 0.03, nose + 0.20); a_.set_ylim(cy - 0.14, cy + 0.14); a_.set_aspect('equal')
    for sp in a_.spines.values(): sp.set_color('#5f6368')
    a_.tick_params(colors='#bdc1c6', labelsize=9); a_.grid(alpha=0.15, color='#9aa0a6')
    a_.set_xlabel('STA (m)', color='#bdc1c6'); a_.set_ylabel('BL (m)' if fin else 'WL (m)', color='#bdc1c6')
    fig.text(0.5, 0.955, 'True-scale section', color='#e8eaed', ha='center', fontsize=15)
    fig.text(0.5, 0.925, title, color='#bdc1c6', ha='center', fontsize=12)
    nf = (nose - A1[..., 0].min()) * 1000
    fig.text(0.08, 0.22, 'nose  +%.1f mm forward' % nf, color='#e8eaed', fontsize=13)
    fig.text(0.08, 0.18, 'inflation  %3d %%' % round(lvl / 12 * 100), color='#e8eaed', fontsize=13)
    fig.text(0.08, 0.11, 'white: deflated (as modelled)\nblue: now\ngrey: wing / tail skin', color='#9aa0a6', fontsize=10.5, va='top')
    fig.canvas.draw(); im = Image.frombuffer('RGBA', fig.canvas.get_width_height(), fig.canvas.buffer_rgba()).convert('RGB'); plt.close(fig)
    SEC[key] = im; return im
try: FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 26); FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 19)
except Exception: FONT = FS = ImageFont.load_default()
REND = {}
def rend(cam, sid):
    k = (cam, sid)
    if k not in REND: REND[k] = Image.open(os.path.join(RD, '%s_%s.png' % (cam, sid))).convert('RGB').resize((1280, 960))
    return REND[k]
# timeline: (group, level, phase)
TL = [(1, 0, 'lead')] * 18
for g in GROUPS:
    TL += [(g, i, 'up') for i in range(1, 13)] + [(g, 12, 'hold')] * 36 + [(g, i, 'down') for i in range(11, -1, -1)] + [(g, 0, 'gap')] * 24
TMP = os.path.join(os.environ.get('MP4_TMP', '/tmp'), '_boot_mp4_frames'); shutil.rmtree(TMP, ignore_errors=True); os.makedirs(TMP)
for n, (g, lvl, ph) in enumerate(TL):
    abbr, desc, cam, *_ = GROUPS[g]
    cv = Image.new("RGB", (CW, CH), (30, 31, 34)); d = ImageDraw.Draw(cv)
    cv.paste(rend(cam, 'def' if lvl == 0 else 'g%d_%02d' % (g, lvl)), (0, 60)); cv.paste(section_img(g, lvl), (1280, 60))
    st = g if lvl > 0 or ph in ('up', 'hold') else 0
    d.text((24, 14), 'DO328JET v1.11 de-ice boots   L:DO328_ICE_STEP = %d   group %d %s: %s' % (st, g, abbr, desc), font=FONT, fill=(232, 234, 237))
    for k in range(1, 6):
        x0 = 24 + (k - 1) * 250; on = (k == g and ph != 'gap' and ph != 'lead')
        d.rectangle([x0, 1030, x0 + 236, 1068], fill=(76, 155, 255) if on else (60, 64, 67))
        d.text((x0 + 12, 1038), '%d  %s' % (k, GROUPS[k][0]), font=FS, fill=(255, 255, 255) if on else (189, 193, 198))
    note = {'gap': 'real gap to the next group 8 s (shortened here)', 'lead': 'boots deflated'}.get(ph, '0.5 s up, held 1.5 s, 0.5 s down (2 s per group)')
    d.text((1290, 1038), note, font=FS, fill=(189, 193, 198))
    cv.save(os.path.join(TMP, 'f%04d.png' % n))
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(TMP, 'f%04d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                '-crf', '20', '-movflags', '+faststart', MP4], check=True)
shutil.rmtree(TMP, ignore_errors=True); print('MP4_DONE', len(TL), 'frames', os.path.getsize(MP4))
