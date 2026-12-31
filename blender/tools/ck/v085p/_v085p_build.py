# DO328JET v0.85 pedestal Dzus (the author 2026-10-19: 'Also confirms the screws on pedestal are similar to overhead' / 'yes line up the
# pedestal Dzus'; OY-NCJ cockpit photo): every pedestal Dzus slot turned fore-aft along the pedestal (world Y projected on the head plane; r2 - r1 was athwartships) +-3 deg
# (seeded), as the overhead in v0.84.  42 slots: 30 domed heads (whole head turned about its axis), 8 audio-panel flat slots, 4 CDU
# corner Dzus; the 14 pan-head Phillips keep their random angles.  Background, on the REVIEW COPY; saves it.  No os.remove / no sleeps.
import bpy, json, os
T = r"C:\dev\do328jet\blender\tools\ck\v085p"
G = {}; exec(open(os.path.join(T, '_v085p_dzus_lib.py'), encoding='utf-8').read(), G)
o = bpy.data.objects['CKPT_PED_TRIM']
if o.get('v085_dzus_aligned'): raise SystemExit('already applied')
L = G['run'](True)
V = G['run'](False)
L['verify_n'] = V['n']; L['verify_max_abs_deg'] = max(abs(a['was_deg']) for p in V['plates'].values() for a in p['aligned'])
o['v085_dzus_aligned'] = 1
json.dump(L, open(os.path.join(T, '_v085p_build.json'), 'w'), indent=1)
bpy.ops.wm.save_mainfile()
print('V085P_BUILD_DONE', L['n'], V['n'], L['verify_max_abs_deg'])
