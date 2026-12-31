# DO328JET cockpit rebuild - label map: ray-cast photo-camera pixels into the scene, return the object name per sample (timer job).
# JOB = {'cam': rend dict, 'box': [u0, v0, u1, v1], 'step': px, 'hide': [prefixes]} -> tools/ck/_cr_label.json {'names': [...], 'grid': [[idx..]], 'hit': [[x,y,z]..]}
import bpy, json, time, traceback, math
from mathutils import Vector
RP = r"C:\dev\do328jet\blender\tools\ck\_cr_label.json"
JOB = globals().get('JOB', {})
def _run():
    R = {'ok': False}; t0 = time.time()
    try:
        c = JOB['cam']; Rm = c['R']; C = Vector(c['C']); f = c['f']; W, H = c['W'], c['H']; cx, cy = c.get('cx', 0), c.get('cy', 0)
        X = Vector(Rm[0]); Y = Vector(Rm[1]); Z = Vector(Rm[2])
        hide = tuple(JOB.get('hide', [])) + ('CUT', 'REF_', 'BAKE_', 'BP_', 'GLASS_', 'FUS_Wiper', 'LIVE_', 'INT_EnvOccluder')
        sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
        vl = bpy.context.view_layer; inlayer = set(o.name for o in vl.objects); changed = []
        for o in bpy.data.objects:
            if o.type != 'MESH' or o.name not in inlayer: continue
            want = not (o.name.startswith(hide) or o.hide_render or any('EXT_Glass' == cc.name for cc in o.users_collection)
                        or (o.data.materials and all(m is not None and m.name == 'M_OH_Click' for m in o.data.materials)))
            if o.hide_get() == want:
                try: o.hide_set(not want); changed.append(o.name)
                except Exception: pass
        dg = bpy.context.evaluated_depsgraph_get()
        u0, v0, u1, v1 = JOB['box']; st = JOB.get('step', 4)
        names = []; idx = {}; grid = []; hits = []
        for v in range(v0, v1, st):
            row = []; hrow = []
            for u in range(u0, u1, st):
                d = (X*((u+0.5-W/2-cx)/f) + Y*((v+0.5-H/2-cy)/f) + Z).normalized()
                ok, loc, nrm, fi, ob, M = sc.ray_cast(dg, C, d, distance=20.0)
                # skip back faces (workbench renders with culling): step through
                k = 0; P = C
                while ok and nrm.dot(d) > 0 and k < 8:
                    P = loc + d*0.0005; ok, loc, nrm, fi, ob, M = sc.ray_cast(dg, P, d, distance=20.0); k += 1
                n = ob.name if ok else '-'
                if n not in idx: idx[n] = len(names); names.append(n)
                row.append(idx[n]); hrow.append([round(loc.x, 4), round(loc.y, 4), round(loc.z, 4)] if ok else None)
            grid.append(row); hits.append(hrow)
        for n in changed:
            o = bpy.data.objects[n]; o.hide_set(not o.hide_get())
        R['changed'] = len(changed)
        R.update(names=names, grid=grid, hit=hits, ok=True)
    except Exception:
        R['err'] = traceback.format_exc()[-2500:]
    R['t'] = round(time.time()-t0, 1); json.dump(R, open(RP, 'w')); return None
json.dump({'ok': None}, open(RP, 'w'))
bpy.app.timers.register(_run, first_interval=0.2)
result = {'started': True}
