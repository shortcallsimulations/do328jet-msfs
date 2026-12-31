# Photo match (open airstair photo): 3D features of the model with the main door OPEN (frame 100), read-only.
#   blender -b <blend> --python pm_feats.py -- <out.json>
import bpy, sys, json, numpy as np
OUT = sys.argv[sys.argv.index('--') + 1:][0]
D = bpy.data; sc = bpy.context.scene; sc.frame_set(100); dg = bpy.context.evaluated_depsgraph_get()
def wv(o):
    ev = o.evaluated_get(dg); me = ev.to_mesh(); M = o.matrix_world
    P = np.array([(M @ v.co)[:] for v in me.vertices]); F = [list(p.vertices) for p in me.polygons]
    mats = [p.material_index for p in me.polygons]; ev.to_mesh_clear(); return P, F, mats
def comps(P, F):
    par = list(range(len(P)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for fl in F:
        for v in fl[1:]:
            a, b = f(fl[0]), f(v)
            if a != b: par[a] = b
    g = {}
    for i in range(len(P)): g.setdefault(f(i), []).append(i)
    return [np.array(v) for v in g.values()]
R = {}
P, F, _ = wv(D.objects['GLASS_Cabin']); win = []
for c in comps(P, F):
    Q = P[c]
    if Q[:, 0].mean() > 0.3 and len(c) > 8: win.append({'c': Q.mean(0).round(4).tolist(), 'h': float(Q[:, 2].max() - Q[:, 2].min()), 'y0': float(Q[:, 1].min()), 'y1': float(Q[:, 1].max())})
R['windows_L'] = sorted(win, key=lambda w: w['c'][1])
P, F, _ = wv(D.objects['DOOR_MainStepLights_L']); R['step_lights'] = sorted([P[c].mean(0).round(4).tolist() for c in comps(P, F)], key=lambda p: -p[2])
for n in ('DOOR_MainStairs_L', 'DOOR_Main_L', 'DOOR_MainRails_L', 'DOOR_MainFlipStep_L', 'NAC_InletCowl_L', 'ENG_Fan_L', 'FUS_DoorFrameMain_L', 'CUT_DOOR_Main_L', 'MLG_WheelOut_L', 'MLG_WheelIn_L'):
    o = D.objects.get(n)
    if o is None: continue
    P, F, _ = wv(o)
    if not len(P): continue
    R[n] = {'lo': P.min(0).round(4).tolist(), 'hi': P.max(0).round(4).tolist()}
    if n == 'NAC_InletCowl_L':
        m = P[:, 1] < P[:, 1].min() + 0.02; R[n]['lip_centre'] = P[m].mean(0).round(4).tolist(); R[n]['lip_r'] = float(np.linalg.norm(P[m] - P[m].mean(0), axis=1).mean())
    if n == 'ENG_Fan_L':
        i = int(np.argmin(P[:, 1])); R[n]['spinner_tip'] = P[i].round(4).tolist()
    if n in ('MLG_WheelOut_L', 'MLG_WheelIn_L'): R[n]['c'] = P.mean(0).round(4).tolist()
    if n == 'DOOR_MainStairs_L':
        cs = comps(P, F); R[n]['n_comps'] = len(cs)
        # the far end of the open door / stair stack (lowest points) and its corners
        low = P[P[:, 2] < P[:, 2].min() + 0.03]; R[n]['low_pts'] = [low[np.argmin(low[:, 1])].round(4).tolist(), low[np.argmax(low[:, 1])].round(4).tolist()]
    if n == 'DOOR_MainRails_L':
        R[n]['comps'] = [{'lo': P[c].min(0).round(4).tolist(), 'hi': P[c].max(0).round(4).tolist(), 'n': len(c)} for c in comps(P, F)]
json.dump(R, open(OUT, 'w'), indent=1)
print('PM_FEATS_DONE')
