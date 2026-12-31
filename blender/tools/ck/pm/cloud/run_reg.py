import json, os
from PIL import Image
from cams import load, photo
from rovl import region
C = load(); A = json.load(open('/mnt/user-data/outputs/_stage/b284/pm_reg.json')); U = json.load(open('regions_used.json'))
os.makedirs('/tmp/claude-0/pm/rg', exist_ok=True)
PH = {}
for v in A['views']:
    nm = v['name']; s = v['scale']
    key = nm if any(t == 'ped' for t, *_ in v['regions']) else nm + '#2'
    dregs = {t: b for t, b in U[key][1]}
    for t, *pb in v['regions']:
        if nm not in PH: PH[nm] = photo(nm, C)
        P, ev, ov = region(nm, t, dregs[t], pb, s, C=C, ph=PH[nm])
        for k, im in (('photo', P), ('rend', ev), ('ovl', ov)): im.save('/tmp/claude-0/pm/rg/%s_%s_%s.jpg' % (nm, t, k), quality=90)
        print(nm, t, P.size, ev.size)
