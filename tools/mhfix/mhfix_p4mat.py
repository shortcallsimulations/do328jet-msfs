# DO328JET mesh-health P4 finish (2026-11-24): the lettering atlas into the repo texture folder (new file, blender\tex\ltx\DO328_MH_LEG.png)
# and M_MHLeg wired like M_LTX_HATCH (UV_TEX -> image -> base colour + alpha, BLEND) so Blender shows what the sim will draw.
# Saves the final review copy (+ .json, base_md5 = main).  Close-ups: p4_prev.py.
#   blender -b <mh_p1234.blend> --python mhfix_p4mat.py -- <main.blend> <out.blend> <atlas png> <unused dir>
import bpy, sys, os, json, time, hashlib, shutil, traceback, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; MAINF, OUT, ATL, RD = a[:4]; os.makedirs(RD, exist_ok=True)
D = bpy.data; sc = bpy.context.scene
REPO = r"C:\dev\do328jet\blender\tex\ltx\DO328_MH_LEG.png"
R = {'src': D.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': []}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
try:
    R['src_md5'] = md5f(D.filepath); R['base_md5'] = md5f(MAINF)
    if os.path.exists(REPO) and md5f(REPO) != md5f(ATL): R['problems'].append('repo atlas exists with other content')
    if R['problems']: raise RuntimeError(str(R['problems']))
    shutil.copy2(ATL, REPO); R['repo_atlas_md5'] = md5f(REPO)
    m = D.materials['M_MHLeg']; m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled'); uv = nt.nodes.new('ShaderNodeUVMap')
    tex = nt.nodes.new('ShaderNodeTexImage'); uv.uv_map = 'UV_TEX'
    img = D.images.load(REPO, check_existing=True); img.alpha_mode = 'STRAIGHT'; tex.image = img
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface']); nt.links.new(uv.outputs['UV'], tex.inputs['Vector'])
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color']); nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
    bsdf.inputs['Roughness'].default_value = 0.5
    try: m.blend_method = 'BLEND'
    except Exception: pass
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    R['image'] = {'name': img.name, 'fp': img.filepath, 'size': list(img.size)}
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, copy=True)
    R['out'] = OUT; R['new_md5'] = md5f(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1, default=str); print('MHFIX_P4MAT_DONE', R.get('ok'))
