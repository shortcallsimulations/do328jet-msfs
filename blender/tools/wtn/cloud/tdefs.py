# template definitions per set (objects, frames) for the WINGS / TAIL / NACELLES layouts
import numpy as np
from tmpl import Planar, Polar
UP = [[-1, 0, 0], [0, -1, 0], [0, 0, 1]]      # seen from above, nose up: aircraft left on the image left
LO = [[1, 0, 0], [0, -1, 0], [0, 0, -1]]      # seen from below, nose up: aircraft left on the image right
SL = [[0, 1, 0], [0, 0, 1], [1, 0, 0]]        # seen from the left (+x), nose left
SR = [[0, -1, 0], [0, 0, 1], [-1, 0, 0]]      # seen from the right (-x), nose right
HT_GROUP = ('EMP_HT', 'EMP_Elevator', 'EMP_ElevTab', 'EMP_DeiceBoot_HT', 'EMP_HingeFair_Elev', 'EMP_HornHeater_Elev', 'EMP_TabHinges',
            'EMP_TabRod', 'EMP_StaticWicks_Elev', 'EMP_ElevHinge')
def objs(g, s): return [i for i, m in enumerate(g.meta) if m['set'] == s]
def polys_of(g, ids): return np.concatenate([np.arange(g.OP[i], g.OP[i + 1]) for i in ids]) if len(ids) else np.zeros(0, np.int64)
def nacelle_axis(g, side):
    P = g.polys('NAC_InletCowl_' + side); V = g.V[np.unique(g.LV[np.isin(g.LP, P)])]
    return 0.5 * (V[:, 0].min() + V[:, 0].max()), 0.5 * (V[:, 2].min() + V[:, 2].max())
def tri_groups(g, oc):
    """per triangle of TALL (= set tris then occluder tris): object name list index into NAMES_ALL, and the set name (or '' for occluders)"""
    names = list(g.names) + [str(n) for n in oc['NAMES']]
    obj = np.concatenate([g.POBJ[g.TP], len(g.names) + oc['OID']])
    sets = np.array([m['set'] for m in g.meta] + [''] * len(oc['NAMES']))
    return names, obj, sets[obj]
DETAIL = ('Details', 'InletFast', 'InletLouvre', 'FuelCap', 'StaticWicks', 'TabHinges', 'TabRod', 'ElevHinge', 'SplArm', 'SplHorn', 'SplAct',
          'RudderFootBracket', 'AirDeflector')
def nodetail(g, P): return P[np.array([not any(k in g.names[g.POBJ[p]] for k in DETAIL) for p in P], bool)] if len(P) else P
def templates(g, TALL, names, tobj, tset):
    T = {}
    zmin = TALL[:, :, 2].min(1); zmax = TALL[:, :, 2].max(1); xmin = TALL[:, :, 0].min(1); xmax = TALL[:, :, 0].max(1)
    nm = np.array(names)
    W = objs(g, 'WINGS'); PW = nodetail(g, polys_of(g, W))
    oU = zmax > 3.6; oL = zmax > 3.55
    T['WING_UP_L'] = ('WINGS', Planar(UP), PW[g.PC[PW, 0] > 0], oU); T['WING_UP_R'] = ('WINGS', Planar(UP), PW[g.PC[PW, 0] < 0], oU)
    T['WING_LO_L'] = ('WINGS', Planar(LO), PW[g.PC[PW, 0] > 0], oL); T['WING_LO_R'] = ('WINGS', Planar(LO), PW[g.PC[PW, 0] < 0], oL)
    TL = objs(g, 'TAIL'); ht = [i for i in TL if g.names[i].startswith(HT_GROUP)]
    fin = [i for i in TL if i not in ht and not g.names[i].startswith('EMP_VentralStrake')]
    PH = nodetail(g, polys_of(g, ht)); PF = nodetail(g, polys_of(g, fin))
    T['FIN_L'] = ('TAIL', Planar(SL), PF, xmin < 0.5); T['FIN_R'] = ('TAIL', Planar(SR), PF, xmax > -0.5)
    T['HT_UP'] = ('TAIL', Planar(UP), PH, zmax > 6.8); T['HT_LO'] = ('TAIL', Planar(LO), PH, zmax > 6.6)
    NA = objs(g, 'NACELLES')
    for side, sgn in (('L', 1), ('R', -1)):
        xc, zc = nacelle_axis(g, side)
        nac = [i for i in NA if g.names[i].startswith('NAC_') and g.names[i].endswith('_' + side)]
        pyl = [i for i in NA if g.names[i].startswith('PYL_') and g.names[i].endswith('_' + side)]
        PN_ = nodetail(g, polys_of(g, nac)); PP = nodetail(g, polys_of(g, pyl))
        out = sgn * (g.PC[PN_, 0] - xc) > 0
        # outboard: seen from outboard, nose toward... L outboard = from +x (nose left: a = y); R outboard = from -x (nose right: a = -y)
        cx = 0.5 * (TALL[:, :, 0].min(1) + TALL[:, :, 0].max(1)); cz = 0.5 * (zmin + zmax)
        near = np.hypot(cx - xc, cz - zc) < 1.1
        occN = near & (tset != 'WINGS') & ~np.char.startswith(nm[tobj], 'NAC_' if False else '#')
        occP = (np.abs(cx - xc) < 0.6) & ~np.char.startswith(nm[tobj], 'NAC_') & ~np.char.startswith(nm[tobj], 'ENG_')
        T['NAC_OUT_' + side] = ('NACELLES', Polar(xc, zc, sgn, sgn), PN_[out], occN)
        T['NAC_IN_' + side] = ('NACELLES', Polar(xc, zc, -sgn, -sgn), PN_[~out], occN)
        T['PYL_OUT_' + side] = ('NACELLES', Planar(SL if sgn > 0 else SR), PP, occP)
        T['PYL_IN_' + side] = ('NACELLES', Planar(SR if sgn > 0 else SL), PP, occP)
    return T
