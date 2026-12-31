# DO328JET - overhead v3 preview harness: rebuilds whole sub-panels from the CURRENT build_overhead.py as PV_<panel> objects (originals
# hidden for the render), renders close-ups with _oh2rend.close().  exec() with
#   PV_PANELS = ('ELEC', ...)      panels to rebuild
#   SHOTS = [(name, panel_id, px, py, dist, ox, oy, lens, POSE)]   px / py = handout px of the target; POSE = {suffix_glob: (prop, val)}
#   CLEAN = True                    remove every PV_ object / collection and unhide the originals (no render)
# First call caches the placement solve in builtins._ohpv (the liner / skin BVH trees are slow); later calls re-exec only the data,
# the libraries and the control builders.
import bpy, builtins, math, fnmatch
SCR = r"C:\dev\do328jet\blender"
src = open(SCR+r"\build_overhead.py", encoding="utf-8").read()
i_del = src.index("# ------------------------------------------------------------------ remove the previous overhead")
i_lin = src.index("LIN = bpy.data.objects[\"CKPT_Liner\"]")
i_ctl = src.index("# =================================================================== controls")
i_bld = src.index("# =================================================================== build the panels")
i_cb = src.index("# ------------------------------------------------------------------ grille panel")
i_pal0 = src.index("PALETTE.update({"); i_pal1 = src.index("scn = bpy.context.scene")
CLEAN = globals().get('CLEAN', False)
res = {}
if CLEAN:
    for o in [o for o in bpy.data.objects if o.name.startswith("PV_")]:
        me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
    for c in [c for c in bpy.data.collections if c.name.startswith("PV_")]: bpy.data.collections.remove(c)
    for o in bpy.data.objects:
        if o.name.startswith("OH_") and o.get('_pv_hidden'):
            o.hide_render = False; del o['_pv_hidden']
    res['clean'] = True
else:
    g = getattr(builtins, '_ohpv', None)
    if g is None:
        g = {'__name__': 'ohpv'}
        exec(src[:i_del]+src[i_lin:i_ctl], g)
        builtins._ohpv = g; res['solve'] = 'fresh'
    else:
        exec(src[i_pal0:i_pal1], g)
        exec("G = {}; exec(open(SCR+r'\\oh_geom.py', encoding='utf-8').read(), G)", g)
        exec("exec(open(SCR+r'\\ctl_lib.py', encoding='utf-8').read()); exec(open(SCR+r'\\legend_lib.py', encoding='utf-8').read())", g)
        exec("OS = {}; exec(open(SCR+r'\\oh_sys.py', encoding='utf-8').read(), OS); OA = {}; exec(open(SCR+r'\\oh_art.py', encoding='utf-8').read(), OA)", g)
        res['solve'] = 'cached'
    exec(src[src.index("# =================================================================== panels"):i_ctl], g)
    exec(src[i_ctl:i_bld], g)
    PV_PANELS = tuple(globals().get('PV_PANELS', ()))
    loop = src[i_bld:i_cb]
    loop = loop.replace("for p in G['PANELS']:", "for p in [q for q in G['PANELS'] if q['id'] in PV_PANELS]:")
    loop = loop.replace('C_P = coll("OH_"+pid, C_OH)', 'C_P = coll("PV_"+pid, bpy.context.scene.collection)')
    loop = loop.replace('"OH_%s_Panel" % pid', '"PV_%s_Panel" % pid').replace('nm = "OH_%s_%s%s"', 'nm = "PV_%s_%s%s"')
    g['PV_PANELS'] = PV_PANELS
    exec(loop, g)
    for pid in PV_PANELS:
        for o in bpy.data.objects:
            if o.name.startswith("OH_%s_" % pid) and not o.hide_render: o.hide_render = True; o['_pv_hidden'] = 1
    bpy.context.view_layer.update()
    res['built'] = {pid: g['info'].get(pid) for pid in PV_PANELS}
    SHOTS = globals().get('SHOTS', [])
    if SHOTS:
        r = {'__name__': '__main__', 'SHOTS': []}; exec(open(SCR+r"\_oh2rend.py", encoding="utf-8").read(), r)
        S = g['S']; done = []
        for (name, pid, px, py, dist, ox, oy, lens, pose) in SHOTS:
            p = [q for q in g['G']['PANELS'] if q['id'] == pid][0]; x0, y0, x1, y1 = p['rect']
            cx = (x0+x1)/2; cy = min(max((y0+y1)/2, y0+1), y1-1) if p.get('shape', 'rect') == 'rect' else y0+5
            saved = []
            for pat, (prop, val) in (pose or {}).items():
                for o in bpy.data.objects:
                    if o.name.startswith("PV_") and fnmatch.fnmatch(o.name, pat):
                        saved.append((o, o.location.copy(), o.rotation_euler.copy()))
                        if prop == 'lz': o.location.z += val
                        else: e = o.rotation_euler.copy(); e['xyz'.index(prop[1])] += math.radians(val); o.rotation_euler = e
            bpy.context.view_layer.update()
            done.append(r['close'](name, "PV_%s_Panel" % pid, (px-cx)*S, -(py-cy)*S, dist, ox, oy, lens, (1400, 1000)))
            for o, l, e in saved: o.location = l; o.rotation_euler = e
        bpy.context.view_layer.update()
        res['done'] = done
result = res
