# compare two _wtn_sig.py outputs: report every difference (cloud or device python)
import json, sys
A = json.load(open(sys.argv[1])); B = json.load(open(sys.argv[2])); allowed = set(json.load(open(sys.argv[3]))) if len(sys.argv) > 3 else set()
R = {'objects_added': sorted(set(B['objects']) - set(A['objects'])), 'objects_removed': sorted(set(A['objects']) - set(B['objects'])),
     'materials_diff': [sorted(set(A['materials']) ^ set(B['materials']))], 'images_diff': [x for x in A['images'] if x not in B['images']] + [x for x in B['images'] if x not in A['images']],
     'actions_diff': sorted(k for k in set(A['actions']) | set(B['actions']) if A['actions'].get(k) != B['actions'].get(k))}
ch = {}
for n in set(A['objects']) & set(B['objects']):
    a, b = A['objects'][n], B['objects'][n]; d = []
    for k in set(a) | set(b):
        if a.get(k) != b.get(k):
            if k == 'mesh':
                d += ['mesh.' + kk for kk in set(a['mesh']) | set(b['mesh']) if a['mesh'].get(kk) != b['mesh'].get(kk)]
            else: d.append(k)
    if d: ch[n] = sorted(d)
R['changed'] = len(ch)
R['changed_kinds'] = sorted({tuple(v) for v in ch.values()})
R['unexpected'] = sorted(n for n, v in ch.items() if n not in allowed or not set(v) <= {'uvs', 'uv_active', 'mesh.attrs'})
R['allowed_changed'] = len([n for n in ch if n in allowed])
R['ok'] = not (R['objects_added'] or R['objects_removed'] or R['materials_diff'][0] or R['images_diff'] or R['actions_diff'] or R['unexpected'])
print(json.dumps(R, indent=1)[:4000])
