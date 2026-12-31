import sys; sys.path.insert(0, '/home/claude/do328/ns'); from geo import *
obs = {'WSR_IT': ((801, 299),), 'WSR_IB': ((797, 387.5),), 'WSR_OT': ((662.5, 314),), 'WSR_OB': ((610, 391),),
       'WSL_IT': ((834, 301),), 'WSL_IB': ((834, 387.5),), 'WSL_OT': ((971, 316),), 'WSL_OB': ((1029, 396),),
       'INLET_R': ((287, 460), 0.5), 'INLET_L': ((1354, 471), 0.5)}
W, H = 1600, 1067
x0 = []
for dist in (5, 8, 12, 18):
    for el in (-5, 0, 5):
        e = math.radians(el); F = np.array([0, math.cos(e), math.sin(e)]); C = np.array([0, 3.2, 2.6]) - F*dist
        x0.append([*C, 0.0, e, 0, 1600*dist/12, 0, 0])
c, e = solve(obs, W, H, x0, pp_sigma=40, k1_sigma=0.1)
json.dump(c.to_json(), open('/home/claude/do328/ns/cams/p11.json', 'w'))
