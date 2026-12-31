# cpm2 review views: cpm1 solved / look-alike cameras (after only; cpm1 'main' renders are the before) + new close-ups (before + after)
import json
c1 = json.load(open('/home/claude/do328/cabin/pm/cab_cpm1_views.json'))
OLD = ('p49_aft', 'p50_fwd', 'p45_psu', 'p51_window', 'p40_seats', 'p27_seatback')
V = []
for v in c1['views']:
    if v['name'] in OLD: v = dict(v); v['skip_tags'] = ['before']; V.append(v)
NEW = [  # name, cam, tgt, lens, W, H, extra
    ('s_front_L', (0.22, 9.02, 2.62), (0.78, 9.72, 2.36), 24, 1440, 1080, {}),
    ('s_front_R', (0.30, 9.10, 2.62), (-0.52, 9.80, 2.36), 22, 1440, 1080, {}),
    ('s_rear_L', (0.35, 10.38, 2.70), (0.76, 9.98, 2.50), 24, 1080, 1080, {}),
    ('psu_obl', (0.05, 9.45, 2.85), (-0.50, 8.98, 3.18), 28, 1440, 1080, {}),
    ('win_obl', (0.70, 9.45, 2.78), (1.13, 9.84, 2.74), 28, 1080, 1080, {}),
    ('win_shade', (0.70, 9.45, 2.78), (1.13, 9.84, 2.74), 28, 1080, 1080, {'frame': 50, 'anim_only': ['CAB_Shade_L']}),
]
for name, cam, tgt, lens, W, H, ex in NEW:
    V.append(dict(name=name, cam=list(cam), tgt=list(tgt), lens=lens, W=W, H=H, scale=1.0, **ex))
d = {k: c1[k] for k in c1 if k != 'views'}; d['views'] = V
json.dump(d, open('cab_cpm2_views.json', 'w'), indent=1)
print([v['name'] for v in V])
