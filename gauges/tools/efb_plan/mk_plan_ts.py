# DO328JET EFB: writes efb/acplanData.ts from the traced top view (trace_plan.py json).  python3 mk_plan_ts.py plan.json <out.ts>
# Our own exterior (paint-kit shell) -> Blender ortho plan render (plan_render.py) -> contour trace -> this.  Splits for the EFB overlays:
# nacelles + wings L / R (centreline px 1200), fuselage sections at fixed stations (nose / fwd / ctr / aft / tail cone), gear doors dropped.
import json, re, sys
P = json.load(open(sys.argv[1]))['paths']
def subs(d): return [list(map(int, re.findall(r'-?\d+', s))) for s in re.findall(r'M[^Z]*Z', d)]
def pts(f): return list(zip(f[0::2], f[1::2]))
def clip(poly, inside, cut):
    """Sutherland-Hodgman against one half-plane"""
    out = []
    for i in range(len(poly)):
        s, e = poly[i - 1], poly[i]
        if inside(e):
            if not inside(s): out.append(cut(s, e))
            out.append(e)
        elif inside(s): out.append(cut(s, e))
    return out
def cutx(x0):
    return lambda s, e: (x0, s[1] + (e[1] - s[1]) * (x0 - s[0]) / (e[0] - s[0]))
def cuty(y0):
    return lambda s, e: (s[0] + (e[0] - s[0]) * (y0 - s[1]) / (e[1] - s[1]), y0)
def band(poly, y0, y1):
    p = clip(poly, lambda q: q[1] >= y0, cuty(y0)) if y0 is not None else poly
    return clip(p, lambda q: q[1] <= y1, cuty(y1)) if y1 is not None and p else p
def d_of(polys): return ' '.join('M' + ' '.join('%d %d' % (round(x), round(y)) for x, y in p) + 'Z' for p in polys if len(p) > 2)
CX = 1200
wing = [pts(f) for f in subs(P['wing'])]
nac = [pts(f) for f in subs(P['nac'])]
fus = [pts(f) for f in subs(P['fus'])]
main = max(fus, key=len)
SEC = (('secNose', None, 570), ('secFwd', 570, 990), ('secCtr', 990, 1250), ('secAft', 1250, 2050), ('secTail', 2050, None))
out = {
  'wingL': d_of([clip(p, lambda q: q[0] <= CX, cutx(CX)) for p in wing]),
  'wingR': d_of([clip(p, lambda q: q[0] >= CX, cutx(CX)) for p in wing]),
  'nacL': d_of([p for p in nac if sum(x for x, _ in p) / len(p) < CX]),
  'nacR': d_of([p for p in nac if sum(x for x, _ in p) / len(p) >= CX]),
  'tail': P['tail'], 'fus': P['fus'], 'glass': P['glass'],
}
for k, a, b in SEC: out[k] = d_of([band(main, a, b)])
L = ['// DO328JET EFB - top view of OUR exterior model (paint-kit shell, Blender plan render + contour trace: _stage/v184e plan_render.py,',
     '// trace_plan.py, mk_plan_ts.py).  GENERATED - do not edit.  Units: render px (2400 px = 24 m), nose up, aircraft left = screen left.',
     '//   model glTF point (x + left, z + fwd, m) -> plan (px, py) = (1200 - 100 x, 1200 - 100 (z + 1.1))',
     '//   fuselage sections (py): nose < 570 < fwd < 990 < ctr < 1250 < aft < 2050 < tail cone',
     'export const PLAN = {']
for k, v in out.items(): L.append("  %s: '%s'," % (k, v))
L.append('};')
L.append('export type PlanPart = keyof typeof PLAN;')
open(sys.argv[2], 'w').write('\n'.join(L) + '\n')
print('ok', {k: len(v) for k, v in out.items()})
