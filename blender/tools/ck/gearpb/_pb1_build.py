# DO328JET main-panel push buttons (the author 2026-10-20: "remove the silver lining from the nws push button and all other push buttons on
# the main instrument panel"): every main-panel switch-light bezel M_OH_BezelSilver -> M_FGP_Bezel (the dark bezel used for the
# glareshield MWC / GS CNCL in gs8).  Main panel only: NWS, FLAPS OVR, COM1 HOT, TCAS ALRT L / R (the only M_OH_BezelSilver users).
import bpy
A_ = globals().get('ARGS', {}) or {}
BEZ = bpy.data.materials.get(A_.get('bezel_mat', 'M_FGP_Bezel'))
R_ = {'swapped': [], 'missing': []}
for nm in ('CKPT_MP_NWS', 'CKPT_MP_FLAPS_OVR', 'CKPT_MP_COM1_HOT', 'CKPT_MP_TCAS_ALRT_L', 'CKPT_MP_TCAS_ALRT_R'):
    o = bpy.data.objects.get(nm)
    if not o or not BEZ: R_['missing'].append(nm); continue
    if o.data.users > 1: o.data = o.data.copy()
    for i, ms in enumerate(o.data.materials):
        if ms and ms.name == 'M_OH_BezelSilver': o.data.materials[i] = BEZ; R_['swapped'].append(nm)
R_['silver_left'] = sorted(o.name for o in bpy.data.objects if o.type == 'MESH' and any(m and m.name == 'M_OH_BezelSilver' for m in o.data.materials))
R_['ok'] = not R_['missing'] and not R_['silver_left']
RESULT = R_
