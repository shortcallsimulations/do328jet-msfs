# DO328JET overhead Dzus heads turned 90 deg about their own axis (squawk claude/interior_frames_redo_squawks.md #10, the author: the overhead
# Dzus "will need to be rotated 90 degrees" - slots athwartships +-3 deg since v0.84n -> fore-aft; repeated 2026-10-22: "Fasteners need to
# be rotated 90° I believe that was one of our writeups").  Pedestal Dzus unchanged ("the pedestal is the correct direction").
# BACKGROUND on the notched + unwrapped file (original materials, before the texture apply): every island of M_OH_Dzus (+ its cut M_OH_Slot)
# faces on the OH_*_Panel meshes is rotated +90 deg about the panel normal through the head centre.  Vertices only - topology, UVs and
# the baked maps follow the geometry, so the texture-set apply (UV json by loop index) stays valid.
# usage: blender -b <in.blend> --factory-startup --python oh_dzus_rot_bg.py -- <out.blend> [deg=90]
import bpy, bmesh, sys, os, json, math, hashlib, traceback
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; DEG = float(a[1]) if len(a) > 1 else 90.0
D = bpy.data; R = {'deg': DEG, 'panels': {}}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
try:
    R['base_md5'] = md5(D.filepath)
    for o in sorted([o for o in D.objects if o.type == 'MESH' and o.name.startswith('OH_') and o.name.endswith('_Panel')], key=lambda o: o.name):
        me = o.data; nm = [m.name if m else '' for m in me.materials]
        if 'M_OH_Dzus' not in nm: continue
        iDz = nm.index('M_OH_Dzus'); iSl = nm.index('M_OH_Slot') if 'M_OH_Slot' in nm else -1
        pm = [i for i, n in enumerate(nm) if n in ('M_OH_Panel', 'M_OH_PanelBlack')]
        bm = bmesh.new(); bm.from_mesh(me)
        R3 = o.matrix_world.to_3x3(); plate = [f for f in bm.faces if f.material_index in pm]; f0 = max(plate, key=lambda f: f.calc_area())
        nL = f0.normal.copy() if (R3 @ f0.normal).z < 0 else -f0.normal
        hf = {f for f in bm.faces if f.material_index in (iDz, iSl)}; seen = set(); n_h = 0; angs = []
        for f in list(hf):
            if f in seen: continue
            st = [f]; seen.add(f); isl = []
            while st:
                g = st.pop(); isl.append(g)
                for e in g.edges:
                    for h in e.link_faces:
                        if h in hf and h not in seen: seen.add(h); st.append(h)
            if not any(g.material_index == iDz for g in isl): continue
            vs = {v for g in isl for v in g.verts}
            c = sum((v.co for v in vs), Vector()) / len(vs)
            rot = Matrix.Rotation(math.radians(DEG), 3, nL)
            for v in vs: v.co = c + rot @ (v.co - c)
            n_h += 1
        bm.to_mesh(me); bm.free(); me.update()
        o['dzus_slot_rot'] = '%+.0f deg (2026-10-22, squawk #10)' % DEG
        R['panels'][o.name] = n_h
    R['heads'] = sum(R['panels'].values()); R['ok'] = R['heads'] == 36
    if not R['ok']: raise RuntimeError('expected 36 heads, found %d' % R['heads'])
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT); R['new_md5'] = md5(OUT)
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(OUT + '.json', 'w'), indent=1); print('OH_DZUS_ROT_DONE', R.get('ok'), R.get('err', '')[-300:])
