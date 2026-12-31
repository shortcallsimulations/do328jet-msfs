# r7e review sheet (local only - contains reference-photo crops): RH side wall mirrored from the LH r7 parts, control-column floor
# boots, LH unchanged check.  Before = the main file as it is now (r6 side wall), after = review r7e.
import sys, os
from PIL import Image
sys.path.insert(0, '/home/claude/do328/pst')
G = {'__name__': 'sheet_lib'}
exec(compile(open('/home/claude/do328/pst/sheet_r7d.py').read().split('# ---------------------------------------------------------------- assembly')[0], 'sheet_r7d_head', 'exec'), G)
fit, row, stack = G['fit'], G['row'], G['stack']
S = '/home/claude/do328/pst/sheet/'
BASE = '/mnt/user-data/uploads/do328jet/blender/review/'
E = BASE + 'pst_r7e/rend/r7e_'; E2 = BASE + 'pst_r7e2/rend/r7e_'; B = BASE + 'pst_r7e/before/main_'; D7 = BASE + 'pst_r7d5/rend/r7_'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/mnt/user-data/outputs/review/ck_pillar_r7e.jpg'
NOTES = sys.argv[2:] if len(sys.argv) > 2 else []
def P(p, box=None):
    return fit(p, box) if os.path.exists(p) else fit(Image.new('RGB', (CW, CH), (60, 20, 20)))
CW, CH = G['CW'], G['CH']
rows = []; BB = (0, 520, 2412, 1648)
rows.append(row('Control-column floor boot - TMJ Fig. 5 (installed view) vs the model',
                [('TMJ Fig. 5, LH column base (bottom right)', P(S + 'p_tmj.jpg', (980, 640, 1536, 1024))), ('main file now (13 x 17 cm block)', P(B + 'boot_mat.png')), ('r7e: leather boot, folds, hem, screwed floor frame', P(E2 + 'boot_mat.png'))]))
rows.append(row('Column boot - other angles',
                [('r7e from above / aft', P(E2 + 'bootT_mat.png')), ('r7e low, inboard', P(E2 + 'bootF_mat.png')), ('r7e RH (mirror)', P(E2 + 'boot_R_mat.png'))]))
rows.append(row('RH side wall - mirrored from the LH r7 parts (no alcove, no tiller on the RH)',
                [('photo (highest quality, RH)', P(S + 'p_hqR.jpg', (0, 900, 1844, 1600))), ('main file now', P(B + 'wall_R_mat.png')), ('r7e', P(E + 'wall_R_mat.png'))]))
rows.append(row('RH first-officer eye view',
                [('photo (ultra-high quality, RH)', P(S + 'p_uhqR.jpg')), ('main file now', P(B + 'eye_R_mat.png')), ('r7e', P(E + 'eye_R_mat.png'))]))
rows.append(row('RH console light + sill',
                [('main file now', P(B + 'fin_R_mat.png')), ('r7e light (fin mirrored)', P(E + 'fin_R_mat.png')), ('r7e sill + vents', P(E + 'sillA_R_mat.png'))]))
rows.append(row('Both sides from the blue front photo camera', [('main file now', P(B + 'blue_mat.png', BB)), ('r7d (LH only)', P(D7 + 'blue_mat.png', BB)), ('r7e', P(E + 'blue_mat.png', BB))]))
rows.append(row('LH unchanged from r7d (check)', [('r7d wall', P(D7 + 'wall_mat.png')), ('r7e wall', P(E + 'wall_mat.png')), ('r7e eye', P(E + 'eye_mat.png'))]))
sh = stack(rows, NOTES, 'DO328JET pillar r7e - RH side wall mirrored + column floor boots (review)')
os.makedirs(os.path.dirname(OUT), exist_ok=True); sh.save(OUT, quality=86); print(OUT, sh.size)
