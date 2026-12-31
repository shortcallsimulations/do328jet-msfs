# preview_box.py <out V/F npz>: build7-equivalent moulding field only in a sub-box round the R/L PFD-corner frame (fast preview).
# Env as build7 (ZL, W_*, FRAME_R, WCLIP, ZBR, W_EXT_TOP ...).
import sys, os, numpy as np
sys.path[:0] = ['/home/claude/do328/sq142', '/home/claude/do328/sq143', '/home/claude/do328/sq147', '/home/claude/do328/sq148']
import mould6, mould4 as M4, mould7
mould7.P7.update(RAIL_DZ=0.0, DLMAX=0.0, BL_POST=0.83, DL_BL0=0.69); mould6.P6['shelf_cut'] = 0.0; mould7.P7['WEDGE'] = True; M4.field_at = mould7.field_at7
for kk in ('ZL', 'W_FLOOR', 'W_FRONT', 'W_YB', 'W_SLANT', 'W_ZB', 'W_BSTOW', 'FRAME_R', 'R_TIP', 'R_YB', 'W_CAP'):
    if os.environ.get(kk): mould7.P7[kk] = os.environ[kk] if kk == 'ZL' else (os.environ[kk] == '1' if kk in ('W_SLANT', 'W_BSTOW', 'FRAME_R') else float(os.environ[kk]))
from scipy import ndimage as _ndi
from mould3 import smax as _smax
_W = np.load(os.environ['WCLIP']); _G, _lo, _h = _W['G'], _W['lo'], float(_W['h']); _D = float(os.environ.get('WC_D', 0.0015)); _K = float(os.environ.get('WC_K', 0.002))
_fa = M4.field_at
def _fa_clip(P, SW):
    f, hc = _fa(P, SW); A = np.asarray(P, float).copy(); A[:, 0] = np.abs(A[:, 0])
    sdw = _ndi.map_coordinates(_G, ((A - _lo) / _h).T, order=1, mode='nearest').astype(f.dtype); sel = f < 0.03
    f = f.copy(); f[sel] = _smax(f[sel], (_D - sdw[sel]).astype(f.dtype), _K); return f, hc
M4.field_at = _fa_clip
M4.BOX.update(lo=np.array([0.48, 3.16, 2.60]), hi=np.array([0.86, 3.62, 2.98]), h=0.003)
V, F, G = M4.build(None, verbose=True); V = mould6.local_smooth(V, F)
np.savez(sys.argv[1], V=V.astype(np.float32), F=F.astype(np.int32)); print('saved', len(V), len(F))
