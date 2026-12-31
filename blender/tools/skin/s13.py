import sys; sys.path.insert(0, '.'); from lm import *
obs = {'CL01': ((1086.4, 490.0),), 'CL02': ((1236.4, 492.3),), 'CL03': ((1381.8, 494.5),), 'CL04': ((1521.8, 497.3),),
       'DL1_F': ((782, 514), 0.3), 'DL1_A': ((936.7, 514), 0.3), 'DL1_T': ((845, 326), 0.7), 'DL1_B': ((845, 702), 0.7),
       'WSL_IB': ((230, 455), 0.5), 'WSL_IT': ((325.8, 375), 0.5), 'WSL_OT': ((467.5, 371.7), 0.5), 'WSL_OB': ((432, 453), 0.5),
       'SWL_FT': ((482, 369.6), 0.5), 'SWL_AT': ((598.8, 364), 0.5), 'SWL_AB': ((632, 475.8), 0.5), 'SWL_FB': ((442.5, 459), 0.5)}
W, H = 1600, 1113
x0 = []
for az in (-60, -75, -90, -105):
    for dist in (8, 14, 25):
        a = math.radians(az); F = np.array([math.sin(a), math.cos(a), 0]); C = np.array([0.5, 6.0, 2.3]) - F*dist
        x0.append([*C, a, 0, 0, W*dist/12, 0, 0])
c, e = solve(obs, W, H, x0, pp_sigma=30)
json.dump(c.to_json(), open('cam_p13.json', 'w'))
