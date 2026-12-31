# DO328JET v0.70 glareshield-ends trial (v7.6, the author's wide + phone photos) - COMPARISON ONLY, nothing saved.
#   0. trial artefacts of the v0.69c runs removed (restore duplicates '<name>.001' identical to their originals)
#   1. _shelf70.py: airframe lining pressed behind the new shelves (idempotent, 'pre70' attribute)
#   2. _fix70.py (= _fix69c.py, _ear61 skipped): register undo -> build_glare (glare_v76) -> build_mainpanel (soffit diagonal, recess box, wings fitted to the pressed
#      lining) -> ckptlights -> register apply -> bevel -> _ear61 / _reveal61 -> hygiene (no liner_earcut, SAVE / BACKUP False)
#   3. windshield reveals / seals and console forward ends back from the pre-trial copy (the partial chain must not change them); the
#      wing fairings removed (v0.69 has none); the panel wings are NOT restored any more (built to the photo outline on the new lining)
#   3b. _hide70.py: the reveals' bottom strip round / aft of the new bead into the lip block
#   4. review renders (_rv70.py, TAG)
import bpy, json, os, traceback
SCR = r"C:\dev\do328jet\blender"; TAG = globals().get('TAG', 't5'); OUTD = SCR+r"\review\gs_end_v070"
B = os.path.join(os.path.dirname(bpy.data.filepath), 'DO328JET_Exterior_pre_v069c_trial.blend')
OUTF = os.path.join(OUTD, '_trial70_%s.json' % TAG); os.makedirs(OUTD, exist_ok=True); open(OUTF, 'w').write('{}')
RES = {'tag': TAG}
JOBS = globals().get('JOBS', ['W', 'P', 'E', 'C', 'F', 'B', 'ER', 'CR', 'BR'])
def same_geo(a, b):
    if a.type != 'MESH' or b.type != 'MESH' or len(a.data.vertices) != len(b.data.vertices): return False
    Ma, Mb = a.matrix_world, b.matrix_world
    return all(((Ma @ va.co)-(Mb @ vb.co)).length < 1e-5 for va, vb in zip(a.data.vertices, b.data.vertices))
dup = {}
for o in list(bpy.data.objects):
    n = o.name
    if n.startswith('CKPT_') and len(n) > 4 and n[-4] == '.' and n[-3:].isdigit():
        base = bpy.data.objects.get(n[:-4])
        if base is not None and same_geo(base, o):
            me = o.data; bpy.data.objects.remove(o, do_unlink=True); dup[n] = 'removed (= %s)' % n[:-4]
            if me is not None and me.users == 0: bpy.data.meshes.remove(me)
        else: dup[n] = 'KEPT (differs from its base)'
RES['dups'] = dup
g = {'__name__': '__main__', 'MODE': 'apply'}
exec(open(SCR+r"\_shelf70.py", encoding='utf-8').read(), g); RES['shelf70'] = g.get('SHELF70')
g = {'__name__': '__main__', 'SAVE': False, 'BACKUP': False, 'EAR61': False}
exec(open(SCR+r"\_fix70.py", encoding='utf-8').read(), g)
def restore():
    names = ['CKPT_ConsoleFwd_L', 'CKPT_ConsoleFwd_R', 'CKPT_Reveal_Windshield_L', 'CKPT_Reveal_Windshield_R',
             'CKPT_Seal_Windshield_L', 'CKPT_Seal_Windshield_R']
    have = {n: bpy.data.objects.get(n) for n in names}
    with bpy.data.libraries.load(B, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in names]
    for o in dst.objects:
        if o is None: continue
        base = max((n for n in names if o.name.startswith(n)), key=len); cur = have.get(base)
        if cur is None:
            rv = bpy.data.objects.get(base.replace('Seal', 'Reveal'))
            (rv.users_collection[0] if rv else bpy.context.scene.collection).objects.link(o); o.name = base; RES[base] = 'relinked'; continue
        old = cur.data; oldname = old.name; cur.data = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if old.users == 0: bpy.data.meshes.remove(old)
        cur.data.name = oldname; RES[base] = 'restored'
    for n in ('CKPT_PanelWing_L_Fairing', 'CKPT_PanelWing_R_Fairing'):
        o = bpy.data.objects.get(n)
        if o:
            me = o.data; bpy.data.objects.remove(o, do_unlink=True); RES[n] = 'removed'
            if me and me.users == 0: bpy.data.meshes.remove(me)
    left = [o.name for o in bpy.data.objects if o.name.startswith('CKPT_') and len(o.name) > 4 and o.name[-4] == '.' and o.name[-3:].isdigit()]
    RES['dups_after'] = left
ST = {'phase': 'wait'}
def tick():
    try:
        if ST['phase'] == 'wait':
            r = json.load(open(SCR+r"\_fix70.json"))
            if not r.get('done') and not r.get('err'): return 2.0
            RES['chain_err'] = r.get('err', ''); st = r.get('steps', {})
            RES['glare'] = st.get('glare'); RES['ear61'] = st.get('ear61'); RES['mainpanel'] = st.get('mainpanel')
            RES['hyg'] = str(st.get('hygiene'))[:400]; RES['n_changed'] = r.get('n_changed'); RES['added'] = r.get('added'); RES['removed'] = r.get('removed')
            restore()
            gh = {'__name__': '__main__', 'DY0': 0.02, 'DZ0': 0.03}; exec(open(SCR+r"\_hide70.py", encoding='utf-8').read(), gh); RES['hide70'] = gh.get('HIDE70')
            ST['phase'] = 'render'; json.dump(RES, open(OUTF, 'w'), default=str); return 0.5
        gg = {'__name__': '__main__', 'TAG': TAG, 'JOBS': JOBS, 'OUT': OUTD}
        exec(open(SCR+r"\_rv70.py", encoding='utf-8').read(), gg); RES['renders'] = gg.get('RV')
        RES['done'] = True; json.dump(RES, open(OUTF, 'w'), default=str); return None
    except Exception:
        RES['err'] = traceback.format_exc()[-2500:]; json.dump(RES, open(OUTF, 'w'), default=str); return None
bpy.app.timers.register(tick, first_interval=10.0)
