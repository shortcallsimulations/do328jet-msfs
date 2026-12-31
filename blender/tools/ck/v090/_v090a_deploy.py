# v0.90a deploy (run only after the author's OK): Interior .gltf / .bin from _export_v090a.  Exterior byte-identical, Interior XML unchanged
# (all nodes / clips present, ILT list identical) -> not redeployed.  Backup -> blender\_deploy_v090a_backup; md5 checks.
import os, shutil, hashlib, json
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
B = r"C:\dev\do328jet\blender"; M = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
BK = os.path.join(B, "_deploy_v090a_backup")
PLAN = [(os.path.join(B, r"_export_v090a\DO328JET_Interior.gltf"), os.path.join(M, "DO328JET_Interior.gltf"), '2b78d68d', 'b2a55077'),
        (os.path.join(B, r"_export_v090a\DO328JET_Interior.bin"), os.path.join(M, "DO328JET_Interior.bin"), '49bd40be', '0592dc2b')]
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
json.dump(R, open(os.path.join(B, r"tools\ck\v090\_v090a_deploy_result.json"), 'w'), indent=1)
RESULT = R
