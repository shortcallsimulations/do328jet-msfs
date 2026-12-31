# build7.py <h> <out.npz> [RAIL_DZ] [DLMAX] [BL_POST]
import sys, time, numpy as np
sys.path[:0] = ['/home/claude/do328/sq142', '/home/claude/do328/sq143', '/home/claude/do328/sq147', '/home/claude/do328/sq148']
import mould6, mould4 as M4, mould7
h = float(sys.argv[1]); out = sys.argv[2]
if len(sys.argv) > 3: mould7.P7['RAIL_DZ'] = float(sys.argv[3])
if len(sys.argv) > 4: mould7.P7['DLMAX'] = float(sys.argv[4])
if len(sys.argv) > 5: mould7.P7['BL_POST'] = float(sys.argv[5])
if len(sys.argv) > 6: mould7.P7['DL_BL0'] = float(sys.argv[6])
if len(sys.argv) > 7: mould6.P6['shelf_cut'] = float(sys.argv[7])
print('shelf_cut', mould6.P6['shelf_cut'], flush=True)
if len(sys.argv) > 8 and sys.argv[8] == 'wedge': mould7.P7['WEDGE'] = True; M4.field_at = mould7.field_at7
import os
for kk in ('ZL', 'W_FLOOR', 'W_FRONT', 'W_YB', 'W_SLANT', 'W_ZB', 'W_BSTOW', 'FRAME_R', 'R_TIP', 'R_YB', 'W_CAP'):
    if os.environ.get(kk): mould7.P7[kk] = os.environ[kk] if kk == 'ZL' else (os.environ[kk] == '1' if kk in ('W_SLANT', 'W_BSTOW', 'FRAME_R') else float(os.environ[kk]))
print('wedge', mould7.P7['WEDGE'], flush=True)
print('P7', mould7.P7, flush=True)
M4.BOX['h'] = h
if os.environ.get('WCLIP'):     # v1.46.1 wall clip: keep the moulding WC_D in front of the final wall (no near-tangent crossing -> clean edge)
    from scipy import ndimage as _ndi
    from mould3 import smax as _smax
    _W = np.load(os.environ['WCLIP']); _G, _lo, _h = _W['G'], _W['lo'], float(_W['h']); _D = float(os.environ.get('WC_D', 0.0015)); _K = float(os.environ.get('WC_K', 0.002))
    _fa = M4.field_at
    def _fa_clip(P, SW):
        f, hc = _fa(P, SW); A = np.asarray(P, float).copy(); A[:, 0] = np.abs(A[:, 0])
        sdw = _ndi.map_coordinates(_G, ((A - _lo) / _h).T, order=1, mode='nearest').astype(f.dtype)
        sel = f < 0.03
        f = f.copy(); f[sel] = _smax(f[sel], (_D - sdw[sel]).astype(f.dtype), _K); return f, hc
    M4.field_at = _fa_clip; print('wall clip', os.environ['WCLIP'], _D, _K, flush=True)
t0 = time.time(); V, F, G = M4.build(None, verbose=True); V = mould6.local_smooth(V, F)
np.savez(out, V=V.astype(np.float32), F=F.astype(np.int32), lo=M4.BOX['lo'], h=h); print('saved', len(V), len(F), '%.0f s' % (time.time() - t0))
