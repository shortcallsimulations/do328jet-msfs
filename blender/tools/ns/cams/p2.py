import sys; sys.path.insert(0, '/home/claude/do328/ns'); from geo import *
obs = {'WSL_IT': ((274, 305),), 'WSL_OT': ((421, 300),), 'WSL_OB': ((451, 379),), 'WSL_IB': ((250, 388),),
       'SWL_FT': ((438.5, 297.5),), 'SWL_AT': ((499, 293),), 'SWL_AB': ((562.5, 405),), 'SWL_FB': ((464, 381),),
       'WSR_IT': ((249, 302.5),), 'WSR_IB': ((225, 389),), 'WSR_OT': ((146, 295),), 'WSR_OB': ((91, 376.5),),
       'WL01': ((668.5, 417.5),), 'WL02': ((704, 417.5),), 'WL03': ((737.5, 417.5),), 'WL04': ((769, 420),), 'WL05': ((801, 420),),
       'WL06': ((823, 422.5),), 'WL07': ((858, 424),), 'WL09': ((919, 427.5), 0.7), 'WL10': ((959, 427.5), 0.7), 'WL11': ((985, 429), 0.7),
       'INLET_L': ((1192, 392), 0.3)}
W, H = 1400, 952
x0 = []
for az in (30, 45, 60):
    for el in (-5, 0, 5):
        for dist in (8, 12, 18):
            a, e = math.radians(az), math.radians(el)
            F = np.array([math.sin(-a)*math.cos(e), math.cos(a)*math.cos(e), math.sin(e)]); C = np.array([0.5, 4.0, 2.5]) - F*dist
            x0.append([*C, -a, e, 0, 1400*dist/10, 0, 0])
c, e = solve(obs, W, H, x0, pp_sigma=30)
json.dump(c.to_json(), open('/home/claude/do328/ns/cams/p2.json', 'w'))
