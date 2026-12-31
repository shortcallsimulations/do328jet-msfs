# v0.91na deploy (the author: "Ok to apply" - normals clean-up step A): copies the exported glTF / bin files from _export_v091na that DIFFER
# from the deployed ones (interior normals; Exterior expected identical).  Model XMLs unchanged (no node names changed).  Backup of the
# replaced files -> blender\_deploy_v091na_backup.  Writes tools\ck\na\_na_deploy_result.json.  DRY (default True): compare only.
import os, shutil, hashlib, json
DRY = globals().get('DRY', True)
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
B = r"C:\dev\do328jet\blender"; M = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
BK = os.path.join(B, "_deploy_v091na_backup"); E = os.path.join(B, "_export_v091na")
NAMES = ["DO328JET_Exterior.gltf", "DO328JET_Exterior.bin", "DO328JET_Interior.gltf", "DO328JET_Interior.bin"]
R = {'dry': DRY, 'pre': []}; todo = []
for n in NAMES:
    a, b = md5(os.path.join(E, n)), md5(os.path.join(M, n)); R['pre'].append((n, a[:8], b[:8], a == b))
    if a != b: todo.append(n)
R['todo'] = todo
if not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n in todo:
        shutil.copy2(os.path.join(M, n), os.path.join(BK, n)); R['backup'].append((n, md5(os.path.join(BK, n))[:8]))
    R['post'] = []
    for n in todo:
        s, d = os.path.join(E, n), os.path.join(M, n); shutil.copy2(s, d); R['post'].append((n, md5(d)[:8], md5(d) == md5(s)))
    R['ok'] = bool(todo) and all(x[2] for x in R['post'])
json.dump(R, open(os.path.join(B, r"tools\ck\na\_na_deploy_result.json"), 'w'), indent=1)
RESULT = R
