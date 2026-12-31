exec(open('fitK.py').read().split("if __name__")[0])
import math
d = json.load(open('fitK.json')); p = d['p']; prof, info = make2(p); QC = info['QC']
x = 0.088   # LH lever BL
def K(th, h):
    th = math.radians(th); r = 0.1052+h; return (x, QC[0]+r*math.sin(th), QC[1]+r*math.cos(th))
for th in (40, 50, 55, 60, 66):
    print(th, [(h, np.round(projA(K(th, h)), 0).tolist()) for h in (0.0, 0.03, 0.05, 0.07, 0.09)])
print('photo B knobs (forward):')
for th in (-40, -30, -20, -10, 0):
    print(th, [(h, np.round(proj(K(th, h)), 0).tolist()) for h in (0.03, 0.05, 0.07, 0.09)])
print('gust bar (x=-0.0228) photo B rows:')
x = (868-723)/2411
for th in (-40, -30, -20, -10, 0, 10):
    print(th, [(h, np.round(proj(K(th, h)), 0).tolist()) for h in (0.03, 0.04, 0.05)])
print('flap handle')
