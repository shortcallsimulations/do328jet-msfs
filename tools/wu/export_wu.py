# Wing-underside pass (2026-11-18, the author: "You can begin on wing now"): READ-ONLY export of the exterior at frame 0 for the cloud photo
# match - evaluated meshes (world space, triangles), UVs of the wing-area objects, downscaled WNG / NAC / FUS textures, the texset map.
# Background only, the main is never saved:
#   blender -b --factory-startup <main.blend> --python export_wu.py -- <out dir>
import bpy, sys, os, json, glob, time, hashlib, traceback
import numpy as np
OUT = sys.argv[sys.argv.index('--') + 1:][0]; os.makedirs(OUT, exist_ok=True)
R = {'t0': time.strftime('%Y-%m-%d %H:%M:%S'), 'main': bpy.data.filepath}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
try:
    R['main_md5'] = md5(bpy.data.filepath)
    sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
    COLS = ['EXT_Fuselage', 'EXT_Wing', 'EXT_WingControls', 'EXT_WingDetails', 'EXT_Empennage', 'EXT_EmpControls', 'EXT_Engine_L',
            'EXT_Engine_R', 'EXT_Doors', 'EXT_Misc', 'EXT_Glass', 'EXT_Nose', 'EXT_Bays', 'EXT_Details']
    ENG_KEEP = ('NAC_InletCowl', 'NAC_CowlDoorL_', 'NAC_CowlDoorR_', 'NAC_Afterbody', 'NAC_Apron', 'NAC_AftDetails', 'NAC_DoorLDetails',
                'NAC_DoorRDetails', 'NAC_InletDetails', 'NAC_InletLouvre', 'NAC_InletFast', 'NAC_OilDoor', 'PYL_')
    UVPRE = ('WING_', 'PYL_', 'NAC_', 'FUS_Body', 'FUS_BellyFairing', 'FUS_WingFairing')
    seen = set(); names = []; Vs = []; Fs = []; Os = []; off = 0; A = {}; meta = {}
    for cn in COLS:
        c = bpy.data.collections.get(cn)
        if c is None: continue
        for o in c.objects:
            if o.type != 'MESH' or o.name in seen: continue
            seen.add(o.name)
            if o.hide_render: continue
            if cn.startswith('EXT_Engine') and not o.name.startswith(ENG_KEEP): continue
            if cn == 'EXT_Bays' and not o.name.startswith(('DOOR_', 'PANEL_')): continue
            if min(abs(s) for s in o.matrix_world.to_scale()) < 1e-4: continue
            ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
            nv = len(me.vertices); nt = len(me.loop_triangles)
            if nt == 0: ev.to_mesh_clear(); continue
            co = np.zeros(nv * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            M = np.array(o.matrix_world, np.float64); W = (co @ M[:3, :3].T + M[:3, 3]).astype(np.float32)
            tv = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get('vertices', tv); tv = tv.reshape(-1, 3)
            if o.name.startswith(UVPRE) and me.uv_layers.get('UV_TEX'):
                tl = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', tl)
                uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers['UV_TEX'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
                A['UV|' + o.name] = uv[tl].reshape(-1, 3, 2)
            mats = [s.material.name if s.material else '' for s in o.material_slots]
            if mats:
                tm = np.zeros(nt, np.int32); me.loop_triangles.foreach_get('material_index', tm); A['MI|' + o.name] = tm.astype(np.int16)
            ev.to_mesh_clear()
            names.append(o.name); Vs.append(W); Fs.append(tv + off); Os.append(np.full(nt, len(names) - 1, np.int32)); off += nv
            meta[o.name] = {'col': cn, 'nv': nv, 'nt': nt, 'mats': mats, 'parent': o.parent.name if o.parent else ''}
    A['V'] = np.concatenate(Vs); A['F'] = np.concatenate(Fs); A['O'] = np.concatenate(Os)
    np.savez_compressed(os.path.join(OUT, 'ext_f0.npz'), **A)
    json.dump({'names': names, 'meta': meta}, open(os.path.join(OUT, 'ext_f0.json'), 'w'), indent=0)
    R['objects'] = len(names); R['verts'] = int(off); R['tris'] = int(sum(len(f) for f in Fs))
    TX = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture"
    R['tex'] = {}
    for nm in ('DO328_WNG_ALBD', 'DO328_WNG_NORM', 'DO328_NAC_ALBD', 'DO328_NAC_NORM', 'DO328_FUS_NORM'):
        p = os.path.join(TX, nm + '.PNG'); im = bpy.data.images.load(p); w, h = im.size
        im.scale(2048, 2048); op = os.path.join(OUT, nm.lower() + '_2k.png')
        im.filepath_raw = op; im.file_format = 'PNG'; im.save(); R['tex'][nm] = {'src': [w, h], 'md5': md5(p)[:8]}
    ts = sorted(glob.glob(r"C:\dev\do328jet\**\texsets_v19*.json", recursive=True), key=os.path.getmtime)
    R['texsets'] = ts[-3:]
    if ts:
        import shutil; shutil.copy2(ts[-1], os.path.join(OUT, 'texsets.json'))
    R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(os.path.join(OUT, 'export_wu_report.json'), 'w'), indent=1); print('EXPORT_WU', R.get('ok'))
