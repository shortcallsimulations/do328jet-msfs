# DO328JET cockpit rebuild - clearance of the lifted interior (['cr_dz'] objects) against the NS4b outer skin, polar radius about the ring
# centre ZC (field file R1 = new skin).  depth = r_point - r_skin (+ = outside).  Result -> tools/ck/_cr_skinclr.json
import bpy, json, time, traceback, numpy as np
RP = r"C:\dev\do328jet\blender\tools\ck\_cr_skinclr.json"
F = json.load(open(globals().get('FIELD', r"C:\dev\do328jet\blender\tools\ck\cr\_ns4b_field.json")))
Y = np.array(F['Y']); TH = np.array(F['TH']); ZC = np.array(F['ZC']); R1 = np.array(F['R1'])
WARN = globals().get('WARN', 0.020)
def depth(W):
    x = np.abs(W[:, 0]); y = W[:, 1]; z = W[:, 2]
    ok = (y > Y[0]) & (y < Y[-1])
    i = np.clip(np.searchsorted(Y, y)-1, 0, len(Y)-2); t = np.clip((y-Y[i])/(Y[i+1]-Y[i]), 0, 1)
    zc = ZC[i]*(1-t)+ZC[i+1]*t; th = np.arctan2(x, z-zc); r = np.hypot(x, z-zc)
    j = np.clip(np.searchsorted(TH, th)-1, 0, len(TH)-2); u = np.clip((th-TH[j])/(TH[j+1]-TH[j]), 0, 1)
    rs = (R1[i, j]*(1-u)+R1[i, j+1]*u)*(1-t)+(R1[i+1, j]*(1-u)+R1[i+1, j+1]*u)*t
    return np.where(ok, r-rs, -9.0), np.degrees(th)
R = {'ok': False, 'obj': {}, 'Y': [Y[0], Y[-1]], 'TH': [float(np.degrees(TH[0])), float(np.degrees(TH[-1]))]}
t0 = time.time()
try:
    dg = bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.get(globals().get('TAG', 'cr_dz')) is None or o.hide_render: continue
        oe = o.evaluated_get(dg); m = oe.to_mesh(); n = len(m.vertices)
        if n == 0: oe.to_mesh_clear(); continue
        co = np.empty(n*3); m.vertices.foreach_get('co', co); co = co.reshape(-1, 3); oe.to_mesh_clear()
        A = np.array(oe.matrix_world); W = co @ A[:3, :3].T + A[:3, 3]
        d, th = depth(W); k = int(np.argmax(d))
        if d[k] > -WARN:
            R['obj'][o.name] = [int((d > 0).sum()), int((d > -WARN).sum()), round(float(d[k])*100, 2), [round(float(v), 3) for v in W[k]], round(float(th[k]))]
    R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-2500:]
R['t'] = round(time.time()-t0, 1); json.dump(R, open(RP, 'w'))
R['obj'] = dict(sorted(R['obj'].items(), key=lambda kv: -kv[1][2])[:45])
result = R
