import sys; sys.path.insert(0, '/home/claude/do328/ns'); from geo import *
obs = {'WSL_IT': ((220, 372.7),), 'WSL_OT': ((279.3, 372),), 'WSL_OB': ((279.3, 401.7),), 'WSL_IB': ((195, 405),),
       'SWL_FT': ((286, 371.7),), 'SWL_AT': ((320, 370),), 'SWL_AB': ((341.7, 409.3),), 'SWL_FB': ((288.3, 404),),
       'WL01': ((447.7, 410.7),), 'WL02': ((481.7, 410.7),), 'WL03': ((514.3, 410),), 'WL04': ((545.7, 409.3),), 'WL05': ((576.7, 408.3),),
       'INLET_L': ((624, 401), 0.4)}
W, H = 1280, 872
x0 = []
for az in (25, 40, 55):
    for dist in (15, 30, 60):
        a = math.radians(az); F = np.array([-math.sin(a), math.cos(a), 0]); C = np.array([0.5, 5.0, 2.5]) - F*dist
        x0.append([*C, -a, 0, 0, 1280*dist/20, 0, 0])
c, e = solve(obs, W, H, x0, pp_sigma=30)
json.dump(c.to_json(), open('/home/claude/do328/ns/cams/p1.json', 'w'))
