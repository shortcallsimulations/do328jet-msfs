# DO328JET ext6c deploy (the author 2026-10-21: "Yes you can remove the port and move the occluder ... You can deploy the far distance cockpit
# views"): main .blend 22c50dff (S3 port removed, INT_EnvOccluder pulled inside the skin) -> Exterior / Interior from blender\_export_ext6c,
# Interior LOD01-04 rebuilt in the cloud (msfs/lod: dump_scene + vis_pass + make_lods with the package textures) from the same export,
# committed to C:\dev\do328jet\_stage\ext6c_lods.  Globals: DRY (default True).
# Refuses on any drift of the deployed files; checks every NODE_ID / ANIM_NAME of the deployed model XMLs in the new glTFs; LOD files are
# md5-checked against the cloud build (LODS).  Backups -> blender\_deploy_ext6c_backup.  Result -> tools\ext5\_ext6c_deploy_result.json
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True); LODS = globals().get('LODS', {})
B = r"C:\dev\do328jet\blender"; M = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
EXP = os.path.join(B, '_export_ext6c'); LD = r"C:\dev\do328jet\_stage\ext6c_lods"; BK = os.path.join(B, '_deploy_ext6c_backup')
BASE = {'DO328JET_Exterior.gltf': 'ad8df6e01fd131fdb8291c89f26bbd9a', 'DO328JET_Exterior.bin': '2ee8ec916dfe9fd1419d2c3c398b2953',
        'DO328JET_Interior.gltf': 'cd58587d0786e666a665eaca53005c34', 'DO328JET_Interior.bin': '6bc22d0e308673582afe4a5baebd511d',
        'DO328JET_Interior_LOD01.gltf': 'b5630b1d6d11e9eff0edda2edbe8b5a8', 'DO328JET_Interior_LOD01.bin': 'e4e066c295e172e077b495c3893524a3',
        'DO328JET_Interior_LOD02.gltf': '303d0fa0caa24a40737220f24a83b2ef', 'DO328JET_Interior_LOD02.bin': '6e58f27b6e48db9aec7228e4a6b8ae6a',
        'DO328JET_Interior_LOD03.gltf': '41a2fd27bddc7373fef78ff43837af26', 'DO328JET_Interior_LOD03.bin': '0a3c4db97f0d5686a15a1556f51529fa',
        'DO328JET_Interior_LOD04.gltf': 'e2d6b6999392e094322dbe877b955fbe', 'DO328JET_Interior_LOD04.bin': 'b8b09b99fb7e2e5defa7981da4e499a3'}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY}
drift = {n: md5(os.path.join(M, n))[:8] for n, m in BASE.items() if md5(os.path.join(M, n)) != m}
R['base_drift'] = drift
if drift: raise RuntimeError('deployed files changed since the check: %s' % drift)
chk = {}
for part in ('Exterior', 'Interior'):
    g = json.load(open(os.path.join(EXP, 'DO328JET_%s.gltf' % part), encoding='utf-8'))
    nodes = {n.get('name') for n in g.get('nodes', [])}; anims = {a.get('name') for a in g.get('animations', [])}
    x = open(os.path.join(M, 'DO328JET_%s.xml' % part), encoding='utf-8', errors='replace').read()
    nid = set(re.findall(r'<NODE_ID>\s*([^<\s]+)\s*</NODE_ID>', x)); an = set(re.findall(r'<ANIM_NAME>\s*([^<\s]+)\s*</ANIM_NAME>', x))
    chk[part] = {'nodes': len(nodes), 'anims': len(anims), 'missing_nodes': sorted(nid - nodes)[:20], 'missing_anims': sorted(an - anims)[:20]}
R['xml_check'] = chk
if any(c['missing_nodes'] or c['missing_anims'] for c in chk.values()): raise RuntimeError('XML references missing: %s' % chk)
src = {}
for n in BASE:
    s = os.path.join(LD if '_LOD0' in n else EXP, n)
    if '_LOD0' in n and LODS.get(n) and md5(s) != LODS[n]: raise RuntimeError('LOD file differs from the cloud build: ' + n)
    src[n] = s
todo = [n for n in BASE if md5(src[n]) != BASE[n]]
R['todo'] = [(n, md5(src[n])[:8], BASE[n][:8]) for n in todo]
if not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n in todo:
        shutil.copy2(os.path.join(M, n), os.path.join(BK, n)); R['backup'].append((n, md5(os.path.join(BK, n))[:8]))
    R['post'] = []
    for n in todo:
        d = os.path.join(M, n); shutil.copy2(src[n], d); R['post'].append((n, md5(d), md5(d) == md5(src[n])))
    R['ok'] = all(x[2] for x in R['post'])
json.dump(R, open(os.path.join(B, r"tools\ext5\_ext6c_deploy_result.json"), 'w'), indent=1)
RESULT = R
