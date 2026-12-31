# v1.10 wing flex - the planned WingFlexLogic (systems host) as a reference model in Python: target tip deflection from the wing's
# net bending load, then a light-damped first bending mode.  Used for the review GIF and to check the TS port.
import math, random, json, sys
KG_LB = 0.45359237
P = {'k_m_per_kg': 0.15 / 13200.0,      # +15 cm at the tip from the ground shape to 1 g cruise (13.5 t, 2 t fuel) - ESTIMATED
     'w_struct_kg': 1500.0, 'w_eng_kg': 1200.0, 'fuel_ref_kg': 1700.0,
     'v_lift_kt': 120.0,                # lift fraction on the ground (IAS / v_lift)^2
     'f_hz': 2.5, 'zeta': 0.12, 'd_max': 0.40}
def target(nz, w_kg, fuel_kg, on_ground, ias_kt, p=P):
    wm = p['w_struct_kg'] + p['w_eng_kg'] + fuel_kg; wm_ref = p['w_struct_kg'] + p['w_eng_kg'] + p['fuel_ref_kg']
    lift = (min(1.0, (ias_kt / p['v_lift_kt']) ** 2) * w_kg) if on_ground else nz * w_kg
    return p['k_m_per_kg'] * (lift - nz * wm + wm_ref)
class Mode:
    def __init__(self, d0=0.0, p=P): self.d = d0; self.v = 0.0; self.p = p
    def step(self, dt, dstar):
        w = 2 * math.pi * self.p['f_hz']; z = self.p['zeta']; n = max(1, int(math.ceil(dt / 0.004))); h = dt / n
        for _ in range(n):
            a = w * w * (dstar - self.d) - 2 * z * w * self.v; self.v += a * h; self.d += self.v * h
        return self.d
def frame(d, p=P): return max(0.0, min(100.0, 50.0 + 50.0 * d / p['d_max']))
if __name__ == '__main__':
    # moderate turbulence in cruise: nz = 1 + filtered noise (sigma ~0.15 g, ~1.5 Hz content) for the GIF
    random.seed(7); fps = 20; T = 4.0; dt = 1.0 / fps
    W, F = 13500.0, 2000.0
    m = Mode(target(1.0, W, F, False, 250)); g1 = g2 = 0.0; out = []; nzs = []
    sub = 0.005; t = 0.0
    for i in range(int(T * fps)):
        for _ in range(int(dt / sub)):
            g1 += (random.gauss(0, 1) * 6.0 - g1 * 9.0) * sub; g2 += (g1 - g2) * 9.0 * sub
            nz = 1.0 + 2.2 * g2
            m.step(sub, target(nz, W, F, False, 250))
        nzs.append(round(nz, 3)); out.append(round(frame(m.d), 3))
    ds = [(f - 50) / 50 * P['d_max'] for f in out]
    print(json.dumps({'fps': fps, 'frames': out, 'nz': nzs, 'd_min': round(min(ds), 3), 'd_max': round(max(ds), 3),
                      'nz_min': min(nzs), 'nz_max': max(nzs)}))
    json.dump({'fps': fps, 'frames': out, 'nz': nzs}, open(sys.argv[1] if len(sys.argv) > 1 else 'gif_frames.json', 'w'))
