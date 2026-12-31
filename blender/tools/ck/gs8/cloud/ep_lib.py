# gs8 end-piece helpers (cloud): skin-margin functions from closeout6 (NS4b field + thin wall), glass inner surface from the end dump
import json, math, numpy as np, sys
sys.path.insert(0, '/home/claude/do328/cr/jn')
src = open('/home/claude/do328/cr/jn/closeout6.py').read()
head = src[:src.index('# --- v3 (2026-10-18)')]
g = {}; exec(head, g)
cabin_margin = g['cabin_margin']; push_in = g['push_in']; glass_pt6 = g['glass_pt']; zb = g['zb']; nW = g['nW']; E0 = g['E0']
from scipy.optimize import brentq
def lining_y(x, z, m=0.015):
    return brentq(lambda y: cabin_margin(np.array([x, y, z]))-m, 2.9, 3.95)
E = json.load(open('/mnt/user-data/uploads/do328jet/blender/tools/ck/gs8/_gs8_end_now.json'))
GV = np.array(E['GLASS_Cockpit']['V']); GT = []
for f, m in E['GLASS_Cockpit']['F']:
    for i in range(1, len(f)-1): GT.append((f[0], f[i], f[i+1]))
GT = np.array(GT); GA, GB, GC = GV[GT[:, 0]], GV[GT[:, 1]], GV[GT[:, 2]]
def glass_hits(x, z):
    P = np.array([x, z]); a = GA[:, [0, 2]]; b = GB[:, [0, 2]]; c = GC[:, [0, 2]]
    v0 = b-a; v1 = c-a; v2 = P-a
    d00 = (v0*v0).sum(1); d01 = (v0*v1).sum(1); d11 = (v1*v1).sum(1); d20 = (v2*v0).sum(1); d21 = (v2*v1).sum(1)
    den = d00*d11-d01*d01; ok = np.abs(den) > 1e-14; den = np.where(ok, den, 1)
    v = np.where(ok, (d11*d20-d01*d21)/den, -1); w = np.where(ok, (d00*d21-d01*d20)/den, -1); u = 1-v-w
    m = (u >= -1e-9) & (v >= -1e-9) & (w >= -1e-9)
    return np.sort((u*GA[:, 1]+v*GB[:, 1]+w*GC[:, 1])[m])
def glass_y(x, z):
    h = glass_hits(abs(x), z); h = h[(h > 3.0) & (h < 3.7)]
    return float(h.max()) if len(h) else None
