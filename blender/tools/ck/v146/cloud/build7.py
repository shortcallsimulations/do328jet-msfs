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
print('wedge', mould7.P7['WEDGE'], flush=True)
print('P7', mould7.P7, flush=True)
M4.BOX['h'] = h
t0 = time.time(); V, F, G = M4.build(None, verbose=True); V = mould6.local_smooth(V, F)
np.savez(out, V=V.astype(np.float32), F=F.astype(np.int32), lo=M4.BOX['lo'], h=h); print('saved', len(V), len(F), '%.0f s' % (time.time() - t0))
