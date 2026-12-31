# DO328JET paint kit - one layered PSD per texture set (2026-11-13; the author: layered PSD, FUS / TAIL / NAC / WNG, guide).
# r3 (2026-11-13, v1.65): WNG / TAIL bases + COMP = the v1.65 maps (black de-ice boots, _stage boots out_r2b).
#   python3 mk_kit.py <SET> <out dir>
# Inputs (cloud): triangles with UVs per set (FUS: fus_tex_v157.npz, object names, Blender v-up, minus the 672 door / hatch wall triangles
# fixed in v1.59; TAIL / NAC / WNG: gd/sets_v157/set_<K>.npz, node names), the deployed maps (ALBD base, COMP AO, FUS NORM).
# Layers (bottom -> top): Base | YOUR LIVERY | Markings & details (keep) | GUIDE panel lines | GUIDE moving parts | GUIDE UV islands /
# unused | GUIDE labels | GUIDE shading (hidden).  GUIDE layers must be hidden before exporting the PNG.
# r2 (FUS): + 'Registration - fixed option example' (hidden, above Markings) and 'GUIDE registration area' (dynamic option), see below.
import sys, os, json, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psdw import write_psd, flatten
Image.MAX_IMAGE_PIXELS = None
K, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
DO = '/home/claude/do328'
CFG = {'FUS': dict(N=8192, base=DO + '/apu/out_r2/DO328_FUS_ALBD_def.PNG', comp=DO + '/apu/out_r2/DO328_FUS_COMP.PNG', norm=DO + '/fus157/DO328_FUS_NORM_v157b.PNG',
                   file='DO328_FUS_ALBD.PNG', title='FUSELAGE (incl. gear doors, nose, tail cone)'),
       'TAIL': dict(N=4096, base=DO + '/boots/out_r2b/DO328_TAIL_ALBD.PNG', comp=DO + '/boots/out_r2b/DO328_TAIL_COMP.PNG', norm=None, file='DO328_TAIL_ALBD.PNG', title='TAIL (fin, rudder, tailplane, elevators)'),
       'NAC': dict(N=4096, base=DO + '/liv6/out_r2/DEFAULT_DO328_NAC_ALBD.PNG', comp=DO + '/pkit/in/DO328_NAC_COMP.PNG', norm=None, file='DO328_NAC_ALBD.PNG', title='NACELLES + PYLONS'),
       'WNG': dict(N=4096, base=DO + '/boots/out_r2b/DO328_WNG_ALBD.PNG', comp=DO + '/boots/out_r2b/DO328_WNG_COMP.PNG', norm=None, file='DO328_WNG_ALBD.PNG', title='WINGS (incl. flaps, ailerons, spoilers)')}
C = CFG[K]; N = C['N']
for k_ in ('base', 'comp', 'norm'):
    if os.environ.get('KIT_' + k_.upper() + '_' + K): C[k_] = os.environ['KIT_' + k_.upper() + '_' + K]
# ---------------------------------------------------------------- triangles
if K == 'FUS':
    d = np.load(DO + '/fus157/fus_tex_v157.npz'); P = d['P'].astype(np.float64); UV = d['UV'].astype(np.float64); names = [str(x) for x in d['names']]; part = d['PART']
    ext = np.maximum(np.ptp(UV[:, :, 0], axis=1), np.ptp(UV[:, :, 1], axis=1)) * N; keep = ext <= 300      # v1.59: these now sit on their skin edge
    P, UV, part = P[keep], UV[keep], part[keep]; vflip = True
else:
    d = np.load(DO + '/gd/sets_v157/set_%s.npz' % K); P = d['P'].astype(np.float64); UV = d['UV'].astype(np.float64); names = [str(x) for x in d['names']]; part = d['PART']
    vflip = bool(int(os.environ.get('KIT_VFLIP', '0')))
pn = np.array(names)[part]
nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
TT = np.zeros((len(P), 3, 8), np.float32); TT[:, :, 0] = UV[:, :, 0]; TT[:, :, 1] = (1.0 - UV[:, :, 1]) if vflip else UV[:, :, 1]
TT[:, :, 2:5] = P; TT[:, :, 5:8] = nrm[:, None, :]
pre = '/tmp/claude-0/kit_%s' % K; TT.tofile(pre + '_tris.f32')
subprocess.run([DO + '/liv5/rast', str(N), pre + '_tris.f32', str(len(TT)), pre], check=True)
tid = np.fromfile(pre + '_tid.i32', np.int32).reshape(N, N); cov = tid >= 0
print(K, 'tris', len(P), 'covered', int(cov.sum()), flush=True)
# ---------------------------------------------------------------- base + markings
def rgba(a, alpha):
    o = np.zeros((N, N, 4), np.uint8); o[..., :3] = a; o[..., 3] = alpha; return o
if C['base']:
    base = np.array(Image.open(C['base']).convert('RGB').resize((N, N), Image.LANCZOS) if Image.open(C['base']).size != (N, N) else Image.open(C['base']).convert('RGB'))
else:
    base = np.full((N, N, 3), 238, np.uint8)
mark = np.zeros((N, N), bool)
for y0 in range(0, N, 1024):                           # r2: blockwise (8K FUS ran out of memory)
    b = base[y0:y0 + 1024]; lum = 0.2126 * b[..., 0] + 0.7152 * b[..., 1] + 0.0722 * b[..., 2]
    mx = b.max(-1).astype(np.float32); sat = (mx - b.min(-1)) / np.maximum(mx, 1)
    mark[y0:y0 + 1024] = cov[y0:y0 + 1024] & ((lum < 150) | (sat > 0.12))   # Memphis rule: only plain white paint takes a livery
mark = ndimage.binary_opening(mark, iterations=1)
for y0 in range(0, N, 1024):
    b = base[y0:y0 + 1024]; lum = 0.2126 * b[..., 0] + 0.7152 * b[..., 1] + 0.0722 * b[..., 2]
    mark[y0:y0 + 1024] |= cov[y0:y0 + 1024] & (lum < 90)
L_base = rgba(base, 255)
L_mark = rgba(base, 0); L_mark[..., 3][mark] = 255
# ---------------------------------------------------------------- guides
def lines_rgba(m, col, a=255):
    o = np.zeros((N, N, 4), np.uint8); o[m, :3] = col; o[m, 3] = a; return o
edge = cov & ~ndimage.binary_erosion(cov, iterations=1, border_value=0)
w = 2 if N >= 8192 else 1
edge_w = ndimage.binary_dilation(edge, iterations=w - 1) if w > 1 else edge
unused = ~cov
pp = 24 if N >= 8192 else 12; tile = ((np.add.outer(np.arange(2 * pp), np.arange(2 * pp)) // pp) % 2 == 0)
hat = np.tile(tile, (N // (2 * pp) + 1, N // (2 * pp) + 1))[:N, :N]
L_uv = np.zeros((N, N, 4), np.uint8); L_uv[unused & hat] = (150, 150, 160, 110); L_uv[unused & ~hat] = (190, 190, 200, 80); L_uv[edge_w] = (20, 60, 160, 255)
MOV = ('DOOR_', 'HATCH_', 'MLG_Door', 'NLG_', 'FUS_ExtPwrDoor', 'FUS_DocHatch', 'EMP_Rudder', 'EMP_Elevator', 'EMP_ElevTab', 'WING_Aileron', 'WING_Spoiler',
       'WING_Flap', 'NAC_CowlDoor', 'NAC_OilDoor', 'NAC_Door')
pid = np.full((N, N), -1, np.int16); pid[cov] = part[tid[cov]]
del tid
movpart = np.array([n.startswith(MOV) for n in names]); movm = cov & movpart[np.clip(pid, 0, None)]
pe = np.zeros((N, N), bool); pe[:, 1:] |= pid[:, 1:] != pid[:, :-1]; pe[1:, :] |= pid[1:, :] != pid[:-1, :]
mov_edge = (pe & (movm | np.roll(movm, 1, 0) | np.roll(movm, 1, 1))) | (edge & movm)
mov_edge = ndimage.binary_dilation(mov_edge, iterations=w)          # r2: 2 px at 4K, 3 px at 8K
L_mov = lines_rgba(mov_edge, (230, 120, 0)); L_mov[movm & ~mov_edge] = (255, 160, 40, 55)
L_pl = np.zeros((N, N, 4), np.uint8)
if C['norm']:
    nimg = np.array(Image.open(C['norm']).convert('RGB')); L_pl[..., :3] = 40
    for y0 in range(0, N, 1024):
        nz = nimg[y0:y0 + 1024, :, 2].astype(np.float32) / 255 * 2 - 1
        dev = np.clip((1 - nz) * 12, 0, 1); dev[~cov[y0:y0 + 1024]] = 0; L_pl[y0:y0 + 1024, :, 3] = (dev * 200).astype(np.uint8)
    del nimg
L_sh = np.zeros((N, N, 4), np.uint8)
if C['comp']:
    ao = np.array(Image.open(C['comp']).convert('RGB').resize((N, N), Image.BILINEAR))[..., 0]
    L_sh[..., :3] = ao[..., None]; L_sh[..., 3] = np.where(cov, 255, 0)
# labels: side / top / belly regions (FUS, NAC) or part names; FWD arrow from the STA gradient in UV
Lab = Image.new('RGBA', (N, N), (0, 0, 0, 0)); dl = ImageDraw.Draw(Lab)
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
pos = np.memmap(pre + '_pos.f32', np.float32, 'r').reshape(N, N, 3); nrmm = np.memmap(pre + '_nrm.f32', np.float32, 'r').reshape(N, N, 3)
def region_label(mask, text, size_frac=0.012, arrow=True):
    lab, n = ndimage.label(mask)
    if n == 0: return 0
    sizes = ndimage.sum(mask, lab, range(1, n + 1)); order = np.argsort(sizes)[::-1]; placed = 0
    objs = ndimage.find_objects(lab)
    for i in order[:2]:
        if sizes[i] < (N * 0.035) ** 2 or sizes[i] < 0.3 * sizes[order[0]]: break
        sl = objs[i]; cc = lab[sl] == i + 1; dt = ndimage.distance_transform_edt(np.pad(cc, 1))[1:-1, 1:-1]   # deepest point, bbox only
        ly, lx = np.unravel_index(np.argmax(dt), dt.shape); cy, cx = sl[0].start + ly, sl[1].start + lx
        comp = np.zeros((N, N), bool); comp[sl] = cc
        fs = max(14, int(N * size_frac)); font = ImageFont.truetype(FB, fs)
        sub = (slice(max(cy - 60, 0), cy + 60), slice(max(cx - 60, 0), cx + 60)); m = comp[sub]
        sta = np.asarray(pos[sub][..., 1])[m]; yy, xx = np.nonzero(m)
        txt = text
        if arrow and len(sta) > 50:
            A = np.c_[xx, yy, np.ones(len(xx))]; g = np.linalg.lstsq(A, sta, rcond=None)[0][:2]
            if np.linalg.norm(g) > 1e-6:
                ang = math.degrees(math.atan2(-g[1], -g[0]))           # image direction of DEcreasing STA = forward
                txt = text + '   FWD ' + '→↗↑↖←↙↓↘'[int(((-ang) % 360 + 22.5) // 45) % 8]
        row = np.nonzero(comp[cy])[0]; avail = (row.max() - row.min()) if len(row) else N   # r2: shrink to fit the island's width
        bb = dl.textbbox((0, 0), txt, font=font); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        while tw > 0.85 * avail and fs > 12:
            fs = int(fs * 0.85); font = ImageFont.truetype(FB, fs); bb = dl.textbbox((0, 0), txt, font=font); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        cx = int(np.clip(cx, row.min() + tw // 2 + 8 if len(row) else cx, row.max() - tw // 2 - 8 if len(row) else cx)) if len(row) and row.max() - row.min() > tw + 16 else cx
        dl.rectangle([cx - tw // 2 - 8, cy - th // 2 - 6, cx + tw // 2 + 8, cy + th // 2 + 10], fill=(255, 255, 255, 170))
        dl.text((cx - tw // 2, cy - th // 2), txt, font=font, fill=(200, 0, 120, 255)); placed += 1
    return placed
X = np.asarray(pos[..., 0], np.float16); NZ = np.asarray(nrmm[..., 2], np.float16); NX = np.asarray(nrmm[..., 0], np.float16)
def P_(*pref): return cov & np.isin(pid, [i for i, n in enumerate(names) if n.startswith(pref)])
side = np.abs(NZ) < 0.6
L_rega = L_regfix = None; area = None
if K == 'FUS':                                      # r2: registration area first, so the side labels avoid it
    RG = dict(y0=16.6, y1=19.0, z0=2.56, z1=3.16); fid = names.index('FUS_Fuselage'); area = np.zeros((N, N), np.int8)
    for y0 in range(0, N, 1024):
        sl_ = slice(y0, y0 + 1024); py = np.asarray(pos[sl_, :, 1]); pz = np.asarray(pos[sl_, :, 2]); px = X[sl_].astype(np.float32); nx = NX[sl_].astype(np.float32)
        inb = cov[sl_] & (pid[sl_] == fid) & (py >= RG['y0']) & (py <= RG['y1']) & (pz >= RG['z0']) & (pz <= RG['z1'])
        area[sl_][inb & (px > 0.3) & (nx > 0.3)] = 1; area[sl_][inb & (px < -0.3) & (nx < -0.3)] = -1
if K == 'FUS':
    skin = P_('FUS_Fuselage', 'FUS_Radome')
    noreg_ = ndimage.binary_dilation(area != 0, iterations=60) == 0
    region_label(skin & (X > 0.3) & side & noreg_, 'LEFT SIDE'); region_label(skin & (X < -0.3) & side & noreg_, 'RIGHT SIDE')
    region_label(skin & (NZ > 0.7), 'TOP'); region_label(skin & (NZ < -0.7), 'BELLY')
elif K == 'NAC':
    sk = P_('engine_', 'NAC_CowlDoor')
    region_label(sk & (X > 0) & (NX > 0.4), 'LEFT ENGINE - OUTBOARD'); region_label(sk & (X < 0) & (NX < -0.4), 'RIGHT ENGINE - OUTBOARD')
    region_label(sk & (X > 0) & (NX < -0.4), 'LEFT ENGINE - INBOARD'); region_label(sk & (X < 0) & (NX > 0.4), 'RIGHT ENGINE - INBOARD')
    region_label(sk & (NZ < -0.7), 'NACELLE UNDERSIDE')
elif K == 'TAIL':
    sk = P_('empennage_')
    region_label(sk & side & (NX > 0.5), 'FIN - LEFT SIDE'); region_label(sk & side & (NX < -0.5), 'FIN - RIGHT SIDE')
    region_label(sk & (NZ > 0.7) & (X > 0.3), 'LEFT TAILPLANE - TOP'); region_label(sk & (NZ > 0.7) & (X < -0.3), 'RIGHT TAILPLANE - TOP')
    region_label(sk & (NZ < -0.7) & (X > 0.3), 'LEFT TAILPLANE - BOTTOM'); region_label(sk & (NZ < -0.7) & (X < -0.3), 'RIGHT TAILPLANE - BOTTOM')
    region_label(P_('EMP_Rudder'), 'RUDDER', 0.009)
elif K == 'WNG':
    sk = P_('wing_')
    region_label(sk & (X > 0) & (NZ > 0.5), 'LEFT WING - TOP'); region_label(sk & (X < 0) & (NZ > 0.5), 'RIGHT WING - TOP')
    region_label(sk & (X > 0) & (NZ < -0.5), 'LEFT WING - BOTTOM'); region_label(sk & (X < 0) & (NZ < -0.5), 'RIGHT WING - BOTTOM')
fl = ImageFont.truetype(FB, max(16, N // 120))
dl.rectangle([N * 0.005, N * 0.004, N * 0.62, N * 0.004 + N // 120 * 3.4], fill=(255, 255, 255, 220))
dl.text((N * 0.01, N * 0.008), 'DO328JET paint kit - %s - export as %s (%dx%d)' % (C['title'], C['file'], N, N), font=fl, fill=(20, 20, 20, 255))
dl.text((N * 0.01, N * 0.008 + N // 120 * 1.5), 'Hide every GUIDE layer before exporting. Orange = moving parts. Blue line = UV island edge. Hatched = not used.', font=ImageFont.truetype(FB, max(12, N // 170)), fill=(60, 60, 60, 255))
L_lab = np.array(Lab)
# r2 (2026-11-13, v1.60): registration on the FUSELAGE template.  the author: "a fixed reg and dynamic reg option for the paint kit".
#   GUIDE registration area = where the sim paints the atc_id (plates REG_Ext_L / _R, reg_build_r1.py variant A: STA 16.6-19.0, WL 2.56-3.16,
#   outer skin of FUS_Fuselage, both sides); 'Registration - fixed option example' (hidden) = placeholder lettering XX-ABC, 0.35 m, in the
#   same spot, reading from outside on both sides (LH nose -> tail, RH tail -> nose), for liveries that paint their own (panel "noreg").
if K == 'FUS':
    rr, cc = np.nonzero(area); t0, l0, t1, l1 = rr.min() - 200, cc.min() - 200, rr.max() + 201, cc.max() + 201
    A = area[t0:t1, l0:l1]; Ab = A != 0
    ga = np.zeros(A.shape + (4,), np.uint8); ga[Ab] = (230, 40, 40, 60)
    edg = Ab & ~ndimage.binary_erosion(Ab, iterations=5); ga[edg] = (230, 40, 40, 255)
    gi = Image.fromarray(ga); gd_ = ImageDraw.Draw(gi)
    for sgn in (1, -1):
        r_, c_ = np.nonzero(A == sgn); cy_, cx_ = int(r_.mean()), int(c_.mean())
        for k_, (txt_, fs_) in enumerate((('SIM-PAINTED REGISTRATION (dynamic option)', 38), ('keep this area plain - or paint your own and set panel = "noreg"', 25))):
            f_ = ImageFont.truetype(FB, fs_); bb_ = gd_.textbbox((0, 0), txt_, font=f_); tw_ = bb_[2] - bb_[0]
            gd_.text((cx_ - tw_ // 2, cy_ - 46 + k_ * 56), txt_, font=f_, fill=(170, 0, 0, 255))
    L_rega = np.array(gi)
    # fixed-option example lettering, sampled in plate coordinates (STA, WL) like the sim's own registration
    FD_ = '/mnt/user-data/uploads/do328jet/fonts/D-DIN-Bold.otf'; PPM = 2000; MG = 100; CAPH = 0.35; zm = 0.5 * (RG['z0'] + RG['z1'])
    W0_, W1_ = zm - CAPH / 2, zm + CAPH / 2
    f0 = ImageFont.truetype(FD_, 1000); hb = f0.getbbox('H'); fs = int(round(1000 * CAPH * PPM / (hb[3] - hb[1]))); ft = ImageFont.truetype(FD_, fs)
    TW_, TH_ = int((RG['y1'] - RG['y0']) * PPM) + 2 * MG, int(CAPH * PPM) + 2 * MG
    ti_ = Image.new('L', (TW_, TH_), 0); td_ = ImageDraw.Draw(ti_); tb_ = ft.getbbox('XX-ABC')
    td_.text(((TW_ - (tb_[2] - tb_[0])) / 2 - tb_[0], MG - ft.getbbox('H')[1]), 'XX-ABC', font=ft, fill=255)
    TA_ = np.asarray(ti_, np.float32) / 255.0
    py = np.asarray(pos[t0:t1, l0:l1, 1]); pz = np.asarray(pos[t0:t1, l0:l1, 2])
    u_ = np.where(A > 0, (py - RG['y0']) * PPM + MG, (RG['y1'] - py) * PPM + MG); v_ = (W1_ - pz) * PPM + MG
    ok_ = Ab | ndimage.binary_dilation(Ab, iterations=20)
    ok_ &= (u_ >= 0) & (u_ <= TW_ - 1.001) & (v_ >= 0) & (v_ <= TH_ - 1.001) & cov[t0:t1, l0:l1]
    al_ = np.zeros(A.shape, np.float32); al_[ok_] = ndimage.map_coordinates(TA_, [v_[ok_], u_[ok_]], order=1)
    L_regfix = np.zeros(A.shape + (4,), np.uint8); L_regfix[..., :3] = (24, 26, 30); L_regfix[..., 3] = np.round(al_ * 255).astype(np.uint8)
    REG_INFO = {'area_texels': {'L': int((area == 1).sum()), 'R': int((area == -1).sum())}, 'crop': [int(t0), int(l0), int(t1), int(l1)]}
layers = [{'name': 'Base - default livery (keep or paint over)', 'rgba': L_base, 'full': True},
          {'name': 'YOUR LIVERY - paint here', 'rgba': np.zeros((N, N, 4), np.uint8)},
          {'name': 'Markings & details - keep above your paint (walkways, placards, boots, soot)', 'rgba': L_mark},
          {'name': 'Registration - fixed option example (hidden; paint your own, then panel = "noreg")', 'rgba': L_regfix, 'off': None, 'hidden': True},
          {'name': 'GUIDE panel lines (hide before export)', 'rgba': L_pl, 'opacity': 160},
          {'name': 'GUIDE moving parts - doors, hatches, surfaces (hide before export)', 'rgba': L_mov},
          {'name': 'GUIDE registration area - sim-painted, dynamic option (hide before export)', 'rgba': L_rega, 'off': None},
          {'name': 'GUIDE UV islands + unused area (hide before export)', 'rgba': L_uv},
          {'name': 'GUIDE labels (hide before export)', 'rgba': L_lab},
          {'name': 'GUIDE shading AO - multiply (hide before export)', 'rgba': L_sh, 'blend': 'mul ', 'opacity': 140, 'hidden': True}]
layers = [l for l in layers if l['rgba'] is not None]
for l in layers:
    if 'off' in l: l['off'] = (int(REG_INFO['crop'][0]), int(REG_INFO['crop'][1]))
if not C['norm']: layers = [l for l in layers if not l['name'].startswith('GUIDE panel')]
if not C['comp']: layers = [l for l in layers if not l['name'].startswith('GUIDE shading')]
comp = flatten(layers, N, N)
psd = os.path.join(OUT, 'DO328JET_PaintKit_%s.psd' % K)
write_psd(psd, N, N, layers, comp)
Image.fromarray(comp).resize((2048, 2048), Image.LANCZOS).save(os.path.join(OUT, 'preview_%s.jpg' % K), quality=88)
json.dump({'set': K, 'N': N, 'tris': int(len(P)), 'covered': int(cov.sum()), 'mark_texels': int(mark.sum()), 'psd_mb': round(os.path.getsize(psd) / 2**20, 1),
           'layers': [l['name'] for l in layers], 'registration': REG_INFO if K == 'FUS' else None}, open(os.path.join(OUT, 'kit_%s.json' % K), 'w'), indent=1)
print('KIT_DONE', K, round(os.path.getsize(psd) / 2**20, 1), 'MB', flush=True)
