# final lines for the glareshield section (2026-10-11): lip bead (top / bottom) and face top (crease) along the span, from the
# straight-on photo rays with the plan constraints found from both photos:
#   lip plan: STA 3.45 at BL 0 (overhang solve) -> 3.51 at the windshield corner BL 0.715 (two-view corner, well conditioned), linear
#   face plan: STA 3.37 (FGP face; straight face, v5.7)
import numpy as np, json
exec(open('gs3/oh_tri2.py').read().split("d=json.load(open('gs3/overhang_px.json'))")[0])
d = json.load(open('gs3/overhang_px.json')); fr = d['front']
fx = np.array([r['x'] for r in fr], float)
def lip_sta(bl): return 3.45+(3.51-3.45)*min(abs(bl), 0.715)/0.715
def on_plan(px, plan):
    a, u = ray(CF, fix('F', CF, *px)); s = (3.45-a[1])/u[1]
    for _ in range(8):
        P = a+s*u; s = (plan(P[0])-a[1])/u[1]
    return a+s*u
out = {}
for k, plan in (('top', lip_sta), ('bb', lip_sta), ('cr', lambda bl: 3.37)):
    fy = medf([r[k] for r in fr], 2)
    out[k] = np.array([on_plan((x, y), plan) for x, y in zip(fx, fy)])
rows = []
for bl in np.arange(0.0, 0.751, 0.05):
    r = [round(bl, 2)]
    for k in ('top', 'bb', 'cr'):
        P = out[k]; m = np.argsort(-P[:, 0]); b = -P[m, 0]; w = P[m, 2]
        r.append(round(float(np.interp(bl, b, w)), 4) if b.min() <= bl <= b.max() else None)
    rows.append(r)
print(' BL   lip top  lip bottom  face top(crease)')
for r in rows: print(r)
json.dump(dict(lip_plan='STA 3.45 + 0.06*min(|BL|,0.715)/0.715', face_plan='STA 3.37', rows=rows,
               corner=[0.715, 3.513, 2.752], fgp_top=[3.3662, 2.8118], crease_c=[3.37, 2.827], bead_top_c=[3.43, 2.8435]), open('gs3/oh_lines.json', 'w'), indent=1)
