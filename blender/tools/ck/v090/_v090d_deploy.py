# v0.90c + v0.90d deploy (the author: "for now deploy both"): Exterior + Interior .gltf / .bin from _export_v090d (the NLG bay roof is
# exterior geometry).  Model XMLs unchanged (no new interactive nodes; clips / ILT checked against the v0.90b export) -> not touched.
# Backup of the deployed files -> blender\_deploy_v090d_backup.  Writes tools\ck\v090\_v090d_deploy_result.json.
import os, shutil, hashlib, json
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
B = r"C:\dev\do328jet\blender"; M = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
BK = os.path.join(B, "_deploy_v090d_backup"); E = os.path.join(B, "_export_v090d")
NAMES = ["DO328JET_Exterior.gltf", "DO328JET_Exterior.bin", "DO328JET_Interior.gltf", "DO328JET_Interior.bin"]
R = {'pre': []}
for n in NAMES:
    R['pre'].append((n, md5(os.path.join(E, n))[:8], md5(os.path.join(M, n))[:8]))
if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
os.makedirs(BK); R['backup'] = []
for n in NAMES:
    shutil.copy2(os.path.join(M, n), os.path.join(BK, n)); R['backup'].append((n, md5(os.path.join(BK, n))[:8]))
R['post'] = []
for n in NAMES:
    s, d = os.path.join(E, n), os.path.join(M, n); shutil.copy2(s, d); R['post'].append((n, md5(d)[:8], md5(d) == md5(s)))
R['ok'] = all(x[2] for x in R['post'])
json.dump(R, open(os.path.join(B, r"tools\ck\v090\_v090d_deploy_result.json"), 'w'), indent=1)
RESULT = R
