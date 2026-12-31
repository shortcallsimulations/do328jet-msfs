# OFFLINE tool: flap hinge-axis solver (pivoting Fowler, TMJ D&A "pivoting Fowler, max 32 deg, relative depth 30 %")
import math, numpy as np
G = {}
exec(open('/home/claude/do328/wing_geom.py').read(), G)
G['init_foil'](open('/home/claude/do328/doa5.dat').read().split('\n'))
exec(open('/home/claude/do328/ctrl_geom.py').read(), G)
sec, z_surf = G['sec'], G['z_surf']
def flap_outline(b, n=24):
    """closed flap section (sta, z) in the STOWED position, nose first, going over the top"""
    S, te, xn, xu, xb, zN, zU, zB, up, lo = G['flap_curves'](b, NB=n)
    top = [(x, z_surf(S, x, 1)) for x in np.linspace(xu, te, n)][1:]
    bot = [(x, z_surf(S, x, -1)) for x in np.linspace(te, xb, n)][1:]
    return np.array(up + top + bot + lo[::-1][1:-1]), dict(S=S, te=te, xn=xn, xu=xu, xb=xb, zU=zU)
def rot(P, pts, deg):
    """TE-down rotation by deg about P in the (sta, z) plane"""
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    d = pts - P
    return np.c_[P[0] + d[:, 0]*c + d[:, 1]*s, P[1] - d[:, 0]*s + d[:, 1]*c]
def shroud_lip(b):
    """lower corner of the fixed shroud trailing edge (upper skin lip over the flap nose)"""
    S = sec(b); xu = G['x_shroud'](b)
    return np.array([xu, z_surf(S, xu, 1) - G['LIP']])
def slot(b, P, deg):
    F, info = flap_outline(b)
    R = rot(P, F, deg)
    T = shroud_lip(b)
    # gap: distance from the shroud lip to the rotated flap contour (upper/nose part)
    gap = np.min(np.hypot(R[:, 0]-T[0], R[:, 1]-T[1]))
    overlap = T[0] - R[:, 0].min()          # + = flap nose forward of the shroud lip
    # clash with fixed wing: flap points inside the fixed (cove) region ahead of the flap?  check vs wing lower skin
    S = info['S']; xs = R[:, 0]
    return gap, overlap, R, T
def pivot_from_axis(b, A0, A1):
    """axis through A0=(bl0, sta0, z0) and A1 -> (sta, z) at BL b"""
    t = (b - A0[0])/(A1[0] - A0[0])
    return np.array([A0[1] + t*(A1[1]-A0[1]), A0[2] + t*(A1[2]-A0[2])])
from matplotlib.path import Path
def fixed_region(b):
    S = sec(b)
    loop = np.array(G['sec_loop'](S, 300))
    cut = np.array(G['flap_prof'](b))
    return Path(loop), Path(cut)
def clash(b, P, degs=np.arange(0, 32.01, 1.0), n=48):
    """max depth (m) of flap outline points inside the FIXED wing (section minus the flap cove) over the travel"""
    F, info = flap_outline(b, n)
    sp, cp = fixed_region(b)
    worst = (0.0, 0)
    for d in degs:
        R = rot(P, F, d)
        ins = sp.contains_points(R) & ~cp.contains_points(R)
        if ins.any():
            # depth: distance to the cutter boundary for inside points
            cv = cp.vertices
            dist = max(np.min(np.hypot(cv[:, 0]-q[0], cv[:, 1]-q[1])) for q in R[ins])
            if dist > worst[0]: worst = (dist, d)
    return worst
