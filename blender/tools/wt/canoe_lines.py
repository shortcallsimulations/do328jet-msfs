import numpy as np
CANOES = [("In", 1.64, 0.100), ("Out", 5.60, 0.078)]
CANOE_NOSE_X = 10.70; CANOE_KEEL_BELOW_HINGE = 0.06; CANOE_FLAT = (10.92, 11.30); CANOE_TAIL_PAST_TE = 0.31
def canoe_lines(bc, w0, side=-1):
    S = sec(bc); te = S['te']; hx, hz = flap_pivot(bc); zb = hz-CANOE_KEEL_BELOW_HINGE
    z_te = z_cam(S, te-0.003); tail_x = te+CANOE_TAIL_PAST_TE; tail_z = z_te-0.05; x0 = CANOE_NOSE_X; z0 = z_surf(S, x0, -1)
    def keel(x):
        if x <= CANOE_FLAT[0]:
            t = (x-x0)/(CANOE_FLAT[0]-x0); s = 1-(1-t)**2.2; return z0+(zb-z0)*s
        if x <= CANOE_FLAT[1]: return zb
        t = (x-CANOE_FLAT[1])/(tail_x-CANOE_FLAT[1]); return zb+(tail_z-zb)*t**1.15
    def top(x):
        if x <= te-0.005: return z_surf(S, x, -1)
        t = (x-(te-0.005))/(tail_x-(te-0.005)); return z_te+(tail_z-z_te)*t
    def width(x):
        wn = min(max((x-x0)/0.14, 0.0), 1.0)**0.5
        wt = 1.0 if x < 11.35 else max(1.0-(x-11.35)/(tail_x-11.35)*0.85, 0.15)
        return w0*wn*wt
    xs = np.linspace(x0+0.001, tail_x, 60)
    K = [(side*bc, x, keel(x)) for x in xs]
    T = [(side*bc, x, top(x)) for x in xs[::-1]]
    Sd = [(side*(bc+width(x)/2), x, 0.5*(keel(x)+top(x))) for x in xs]
    Sd2 = [(side*(bc-width(x)/2), x, 0.5*(keel(x)+top(x))) for x in xs]
    return dict(keel=K, top=T, side_o=Sd, side_i=Sd2, outline=K+T)
