import json, sys
from views import view
from cams import load
C = load(); HIDE = ['CKPT_EFB', 'CKPT_Observer']
R = {  # name: (scale, [(tag, box in camera px)])
 'gsf': (1.677, [('ped', (780, 900, 1720, 1932))]),
 'uhq': (1.0, [('ped', (2095, 2103, 3841, 3825))]),
 'hq': (2.0, [('ped', (1167, 1126, 1905, 2048))]),
 'lg': (1.0, [('ped', (760, 844, 1543, 1536))]),
 'p1': (2.0, [('ped', (330, 280, 700, 686))]),
}
R2 = {
 'uhq': (0.6, [('top', (0, 0, 5820, 1300)), ('wL', (0, 0, 2100, 2300)), ('wR', (3720, 0, 5820, 2300))]),
 'hq': (2.0, [('top', (0, 0, 3072, 760)), ('wL', (0, 60, 1150, 1350)), ('wR', (1922, 60, 3072, 1350))]),
 'gsf': (1.0, [('top', (0, 0, 2576, 760)), ('wL', (0, 0, 950, 1250)), ('wR', (1626, 0, 2576, 1250))]),
 'lg': (1.0, [('top', (0, 0, 2304, 520)), ('wL', (0, 0, 760, 950)), ('wR', (1544, 0, 2304, 950))]),
}
V = []
for k, (s, regs) in R.items(): V.append(view(k, C[k][0], regions=regs, scale=s, hide=HIDE))
for k, (s, regs) in R2.items(): V.append(view(k, C[k][0], regions=regs, scale=s, hide=HIDE, name_suffix=None))
for v in V: v.pop('name_suffix', None)
json.dump({'out': sys.argv[2], 'views': V}, open(sys.argv[1], 'w'), indent=0)
json.dump({k: v for k, v in list(R.items()) + [(k + '#2', v) for k, v in R2.items()]}, open('regions_used.json', 'w'), indent=0)
print([(v['name'], v['scale'], v['regions']) for v in V])
