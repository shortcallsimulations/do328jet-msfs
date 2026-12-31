import sys; sys.path.insert(0, '/home/claude/do328/ns'); from geo import *
obs = {'WSL_IT': ((326.7, 551.7),), 'WSL_OT': ((417.3, 546.7),), 'WSL_OB': ((428.3, 598.3),), 'WSL_IB': ((306.7, 600.0),),
       'SWL_FT': ((427.3, 546.7),), 'SWL_AT': ((468.3, 543.3),), 'SWL_AB': ((505.0, 606.7),), 'SWL_FB': ((441.7, 596.7),),
       'WL01': ((607.5, 607.5), 0.7), 'WL02': ((641, 602.5), 0.7), 'WL03': ((674, 600),), 'WL04': ((707.5, 597.5),), 'WL05': ((741, 600),),
       'WL06': ((766, 600),), 'WL07': ((802.5, 597.5),), 'INLET_L': ((913.5, 595), 0.5)}
W, H = 1200, 919
x0 = []
for az in (20, 35, 50):
    for dist in (20, 50, 100):
        a = math.radians(az); F = np.array([-math.sin(a), math.cos(a), 0]); C = np.array([0.5, 5.0, 2.5]) - F*dist
        x0.append([*C, -a, 0, 0, 1200*dist/12, 0, 0])
c, e = solve(obs, W, H, x0, pp_sigma=30)
json.dump(c.to_json(), open('/home/claude/do328/ns/cams/p6.json', 'w'))
