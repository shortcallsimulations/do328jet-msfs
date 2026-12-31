import bpy, json, os
T = r"C:\dev\do328jet\blender\tools\ck\v085p"
G = {}; exec(open(os.path.join(T, '_v085p_dzus_lib.py'), encoding='utf-8').read(), G)
V = G['run'](False)
w = [((a['was_deg'] + 90.0) % 180.0) - 90.0 for p in V['plates'].values() for a in p['aligned']]
json.dump({'n': V['n'], 'max_abs_wrapped_deg': max(abs(x) for x in w), 'guard': bpy.data.objects['CKPT_PED_TRIM'].get('v085_dzus_aligned')}, open(os.path.join(T, '_v085p_verify.json'), 'w'))
print('V085P_VERIFY_DONE')
