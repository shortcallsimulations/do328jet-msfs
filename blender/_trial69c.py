# DO328JET v0.69c trial loop (glareshield ends from the author's photo): _fix69c.py (glare + mainpanel + ckptlights inside the register
# undo / apply, bevel, _ear61, hygiene; no earcut) -> put back the objects that partial chain must not change (windshield reveals /
# seals, panel wings, console forward ends - from the pre-trial copy) -> render the review views (TAG suffix).  Comparison only.
import bpy, json, os, traceback
from mathutils import Vector
SCR = r"C:\dev\do328jet\blender"; D = SCR+r"\review\gs_end_v069"; TAG = globals().get('TAG', 'tr')
B = os.path.join(os.path.dirname(bpy.data.filepath), 'DO328JET_Exterior_pre_v069c_trial.blend')
OUTF = os.path.join(D, '_trial69c_%s.json' % TAG); open(OUTF, 'w').write('{}')
RES = {}
g = {'__name__': '__main__', 'SAVE': False, 'BACKUP': False}
exec(open(SCR+r"\_fix69c.py", encoding='utf-8').read(), g)
def restore():
    names = ['CKPT_ConsoleFwd_L', 'CKPT_ConsoleFwd_R', 'CKPT_PanelWing_L', 'CKPT_PanelWing_R', 'CKPT_Reveal_Windshield_L', 'CKPT_Reveal_Windshield_R',
             'CKPT_Seal_Windshield_L', 'CKPT_Seal_Windshield_R']
    have = {n: bpy.data.objects.get(n) for n in names}
    with bpy.data.libraries.load(B, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in names]
    for o in dst.objects:
        if o is None: continue
        base = [n for n in names if o.name.startswith(n)][0]; cur = have.get(base)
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
sc = bpy.context.scene; sh = sc.display.shading
HID = [n for n in json.load(open(os.path.join(D, '_r_h2b.json')))['hidden']]
def mkcam(name, loc, tgt, lens):
    cd = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
    ob = bpy.data.objects.get(name) or bpy.data.objects.new(name, cd)
    if ob.name not in sc.collection.objects: sc.collection.objects.link(ob)
    ob.location = loc; ob.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens; cd.clip_start = 0.01
    return ob
JOBS = [('S_photo', 'TMP_PhotoCam', 1206, 2622, True), ('S_sim', ((0.40, 3.78, 2.86), (0.64, 3.30, 2.78), 32), 1600, 1000, False),
        ('S_close', ((0.48, 3.62, 2.88), (0.62, 3.36, 2.80), 30), 1600, 1000, False), ('S_eye', ((0.436, 3.94, 3.08), (0.66, 3.30, 2.70), 40), 1600, 1000, False),
        ('S_fo', ((-0.30, 3.90, 3.02), (0.60, 3.32, 2.76), 40), 1600, 1000, False), ('S_rh', ((-0.40, 3.78, 2.86), (-0.64, 3.30, 2.78), 32), 1600, 1000, False)]
ST = {'phase': 'wait', 'i': 0}
def tick():
    try:
        if ST['phase'] == 'wait':
            r = json.load(open(SCR+r"\_fix69c.json"))
            if not r.get('done') and not r.get('err'): return 2.0
            RES['chain_err'] = r.get('err', ''); RES['ear61'] = r.get('steps', {}).get('ear61'); RES['hyg'] = str(r.get('steps', {}).get('hygiene'))[:300]
            restore(); ST['phase'] = 'render'
            ST['old'] = dict(cam=sc.camera, rx=sc.render.resolution_x, ry=sc.render.resolution_y, rp=sc.render.resolution_percentage,
                             fp=sc.render.filepath, studio=sh.studio_light, wsl=sh.use_world_space_lighting, rot=sh.studiolight_rotate_z)
            return 0.5
        i = ST['i']; old = ST['old']; hide = [bpy.data.objects[n] for n in HID if bpy.data.objects.get(n)]
        if i >= len(JOBS):
            for o in hide: o.hide_render = False
            sh.studio_light = old['studio']; sh.use_world_space_lighting = old['wsl']; sh.studiolight_rotate_z = old['rot']; sc.camera = old['cam']
            sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.render.filepath = old['rx'], old['ry'], old['rp'], old['fp']
            for n in ['TMP_'+j[0] for j in JOBS[1:]]:
                o = bpy.data.objects.get(n)
                if o: bpy.data.objects.remove(o)
            RES['done'] = True; json.dump(RES, open(OUTF, 'w'), default=str); return None
        name, cam, W, H, hid = JOBS[i]
        for o in hide: o.hide_render = hid
        sh.studio_light = 'outdoor.sl'; sh.use_world_space_lighting = True; sh.studiolight_rotate_z = 2.6
        sc.camera = bpy.data.objects[cam] if isinstance(cam, str) else mkcam('TMP_'+name, *cam)
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
        sc.render.filepath = os.path.join(D, '%s_%s.png' % (name, TAG)); bpy.ops.render.render(write_still=True)
        ST['i'] += 1; return 0.2
    except Exception:
        RES['err'] = traceback.format_exc()[-1500:]; json.dump(RES, open(OUTF, 'w'), default=str); return None
bpy.app.timers.register(tick, first_interval=15.0)
