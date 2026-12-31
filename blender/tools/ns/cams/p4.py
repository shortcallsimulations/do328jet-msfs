import sys; sys.path.insert(0, '/home/claude/do328/ns'); from geo import *
obs = {'WSL_IT': ((406.0, 772.7),), 'WSL_OT': ((537.3, 760.0),), 'WSL_OB': ((539.3, 831.7),), 'WSL_IB': ((357.3, 850.7),),
       'SWL_FT': ((552.7, 759.3),), 'SWL_AT': ((627.3, 744.0),), 'SWL_AB': ((675.0, 829.3),), 'SWL_FB': ((554.0, 831.7),),
       'WL01': ((878, 776.5),), 'WL02': ((940, 759),), 'WL03': ((999, 743),), 'WL04': ((1053, 726),), 'WL05': ((1106, 710),),
       'INLET_L': ((1248, 763), 0.5), 'NLGHUB_L': ((441.7, 1165), 0.5), 'MLGHUB_L': ((1255, 950), 0.5), 'WTIP_R': ((65, 523.3), 0.5),
       'HTTIP_L': ((1852, 140), 0.5), 'HTTIP_R': ((1245, 145), 0.5)}
W, H = 1920, 1299
x0 = [[6, -8, 12, math.radians(-30), math.radians(-35), 0, 2500, 0, 0], [10, -12, 15, math.radians(-35), math.radians(-35), 0, 3500, 0, 0],
      [4, -4, 8, math.radians(-25), math.radians(-40), 0, 1500, 0, 0]]
c, e = solve(obs, W, H, x0)
json.dump(c.to_json(), open('/home/claude/do328/ns/cams/p4.json', 'w'))
