# dump the UV_TEX outlines of the FUSELAGE wall polygons that fus_uvfix_r1 changes (stretched in the MAIN file), from <blend>, for the sheet
#   blender -b <blend> --python _fusuv_dump.py -- <out.json> <main_md5_for_selection_json|->
import bpy, sys, json, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; OUT, SEL = a[0], a[1]
T = ['DOOR_Main_L', 'HATCH_TypeIII_L', 'HATCH_TypeIII_R', 'DOOR_MainRailsStowed_L', 'FUS_DoorFrameMain_L', 'FUS_FR1Bulkhead', 'DOOR_MainStructure_L', 'DOOR_MainStairs_L']
sel = json.load(open(SEL)) if SEL != '-' else None
R = {}
for n in T:
    o = bpy.data.objects[n]; me = o.data; uv = me.uv_layers['UV_TEX']
    L = np.empty(len(me.loops) * 2); uv.data.foreach_get('uv', L); L = L.reshape(-1, 2)
    npl = len(me.polygons); ls = np.empty(npl, int); me.polygons.foreach_get('loop_start', ls); lt = np.empty(npl, int); me.polygons.foreach_get('loop_total', lt)
    if sel is None:
        ext = np.array([np.ptp(L[s:s + t], axis=0).max() for s, t in zip(ls, lt)]) * 8192; idx = [int(i) for i in np.nonzero(ext > 300)[0]]
    else: idx = sel[n]['idx']
    R[n] = {'idx': idx, 'uv': [L[ls[p]:ls[p] + lt[p]].round(6).tolist() for p in idx]}
json.dump(R, open(OUT, 'w'))
print('DUMP_DONE')
