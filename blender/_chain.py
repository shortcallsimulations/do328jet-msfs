import bpy, json, time, traceback, os
SCR = r"C:\dev\do328jet\blender"
OUT = SCR+r"\_chain_result.json"
def _run():
    R = {}; T0 = time.time()
    def step(name, fn, extra=None):
        t = time.time()
        try:
            g = {'__name__': '__main__'}
            if extra: g.update(extra)
            if fn: exec(open(SCR+'\\'+fn, encoding='utf-8').read(), g); r = g.get('result')
            else: r = extra['_f']()
            R[name] = {'ok': True, 't': round(time.time()-t, 1), 'r': r}
        except Exception:
            R[name] = {'ok': False, 'err': traceback.format_exc()[-2500:]}
        json.dump(R, open(OUT, 'w'), default=str)
        return R[name]['ok']
    def reorder():
        ob = bpy.data.objects['FUS_Body']; want = ['Mirror', 'Skin', 'Cuts', 'MLGBay', 'NLGBay', 'APUCuts', 'NoseCuts']
        for i, n in enumerate([w for w in want if w in ob.modifiers]): ob.modifiers.move(ob.modifiers.find(n), i)
        fb = bpy.data.objects['FUS_BellyFairing']
        for i, n in enumerate([w for w in ['MLGBay', 'Bays', 'BaysClean'] if w in fb.modifiers]): fb.modifiers.move(fb.modifiers.find(n), i)
        bpy.context.view_layer.update()
        return {'FUS_Body': [m.name for m in ob.modifiers], 'FUS_BellyFairing': [m.name for m in bpy.data.objects['FUS_BellyFairing'].modifiers]}
    ok = step('mlg', 'build_mlg.py')
    if ok: ok = step('reorder', None, {'_f': reorder})
    if ok: ok = step('bays', 'build_bays.py')
    if ok: ok = step('fus2', 'build_fus2.py')
    if ok: ok = step('bake', 'bays_pose.py', {'BAKE': True})
    if ok:
        bpy.ops.wm.save_mainfile()
    R['done'] = True; R['t_total'] = round(time.time()-T0, 1)
    json.dump(R, open(OUT, 'w'), default=str)
    return None
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.5)
