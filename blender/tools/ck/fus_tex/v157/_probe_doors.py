# probe (background, nothing saved): gear-door world bbox per frame + their action / parent chain, to find the closed (glTF rest) pose
import bpy, sys, json
OUT = sys.argv[sys.argv.index('--') + 1]
D = bpy.data; sc = bpy.context.scene; R = {'frame_range': [sc.frame_start, sc.frame_end]}
names = ['MLG_DoorLower_L', 'MLG_DoorMiddle_L', 'MLG_DoorUpper_L', 'NLG_FrontDoor_L', 'NLG_RearDoor_L']
def chain(o):
    out = []
    while o is not None:
        a = o.animation_data.action.name if o.animation_data and o.animation_data.action else None
        out.append((o.name, a, [round(x, 3) for x in (o.animation_data.action.frame_range if a else [])])); o = o.parent
    return out
R['chain'] = {n: chain(D.objects[n]) for n in names}
fr = sorted(set([0, 1, 5, 10, 20, 25, 30, 40, 50, 60, 75, 100, 120, 150, 200, 250, 300] + [sc.frame_start, sc.frame_end]))
R['bbox'] = {}
for f in fr:
    sc.frame_set(f); bpy.context.view_layer.update()
    for n in names:
        o = D.objects[n]; ws = [o.matrix_world @ v.co for v in o.data.vertices[::max(1, len(o.data.vertices) // 200)]]
        R['bbox'].setdefault(n, {})[f] = [[round(min(w[i] for w in ws), 3) for i in range(3)], [round(max(w[i] for w in ws), 3) for i in range(3)]]
json.dump(R, open(OUT, 'w'), indent=1); print('PROBE_DONE')
