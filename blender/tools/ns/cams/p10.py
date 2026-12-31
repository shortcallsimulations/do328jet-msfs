import sys; sys.path.insert(0, '/home/claude/do328/ns'); from geo import *
obs = {'WSL_IT': ((369.3, 649.3),), 'WSL_OT': ((478.3, 618.3),), 'WSL_OB': ((490.7, 693.3),), 'WSL_IB': ((342.7, 736.0),),
       'WSR_IT': ((353.3, 650.0),), 'WSR_IB': ((329.3, 732.7),), 'WSR_OT': ((332.3, 571.7),), 'WSR_OB': ((300.7, 621.7),),
       'SWL_FT': ((491.7, 611.7),), 'SWL_AT': ((551.7, 570.0),), 'SWL_AB': ((608.3, 628.3),), 'SWL_FB': ((510.0, 688.3),)}
W, H = 683, 1029
x0 = []
for az in (-20, 0, 20):
    for el in (-50, -65, -80):
        for dist in (8, 15, 30):
            a, e = math.radians(az), math.radians(el)
            F = np.array([math.sin(a)*math.cos(e), math.cos(a)*math.cos(e), math.sin(e)]); C = np.array([0.3, 3.3, 2.9]) - F*dist
            for roll in (-60, -30, 0, 30, 60):
                x0.append([*C, a, e, math.radians(roll), 700*dist/8, 0, 0])
c, e = solve(obs, W, H, x0, use_k1=False, pp_sigma=20)
json.dump(c.to_json(), open('/home/claude/do328/ns/cams/p10.json', 'w'))
