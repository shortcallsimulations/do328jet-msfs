# v0.90b deploy (run only after the author's OK): Exterior .bin (nose skin bump; .gltf byte-identical) + Interior .gltf / .bin from
# _export_v090b.  Interior XML unchanged (nodes / clips / ILT identical to v0.90a) -> not redeployed.  Backup -> blender\_deploy_v090b_backup.
import os, shutil, hashlib, json
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
B = r"C:\dev\do328jet\blender"; M = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
BK = os.path.join(B, "_deploy_v090b_backup")
PLAN = [(os.path.join(B, r"_export_v090b\DO328JET_Exterior.bin"), os.path.join(M, "DO328JET_Exterior.bin"), '97b6ebd2', '3dd296f6'),
        (os.path.join(B, r"_export_v090b\DO328JET_Interior.gltf"), os.path.join(M, "DO328JET_Interior.gltf"), 'd60136cc', '2b78d68d'),
        (os.path.join(B, r"_export_v090b\DO328JET_Interior.bin"), os.path.join(M, "DO328JET_Interior.bin"), 'bed032cf', '49bd40be')]
R = {'pre': []}
for s, d, ms, md in PLAN:
    a, b = md5(s), md5(d); R['pre'].append((os.path.basename(d), a[:8], b[:8]))
    assert a.startswith(ms), 'source md5 %s %s' % (s, a)
    assert b.startswith(md), 'deployed md5 changed %s %s' % (d, b)
os.makedirs(BK, exist_ok=True); R['backup'] = []
for s, d, ms, md in PLAN:
    bp = os.path.join(BK, os.path.basename(d)); shutil.copy2(d, bp); R['backup'].append((bp, md5(bp)[:8]))
R['post'] = []
for s, d, ms, md in PLAN:
    shutil.copy2(s, d); R['post'].append((d, md5(d)[:8], md5(d) == md5(s)))
R['ok'] = all(x[2] for x in R['post'])
json.dump(R, open(os.path.join(B, r"tools\ck\v090\_v090b_deploy_result.json"), 'w'), indent=1)
RESULT = R
