# v0.90t deploy (the author on the AVX / STBY pass-1 sheets: "Looks great you can deploy"): Interior .gltf / .bin from _export_v090t (MX_M_AVX_TX,
# MX_M_STBY_TX) + texture\DO328_{AVX,STBY}_{ALBD,COMP}.PNG(.xml) from blender\tex\{avx,stby}.  Exterior byte-identical to the deployed v0.90b,
# Interior XML unchanged (nodes / clips / ILT identical) -> not redeployed.  Backup -> blender\_deploy_v090t_backup; md5 checks.
import os, shutil, hashlib, json
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
B = r"C:\dev\do328jet\blender"; P = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"
M = os.path.join(P, "model"); TX = os.path.join(P, "texture"); BK = os.path.join(B, "_deploy_v090t_backup")
PLAN = [(os.path.join(B, r"_export_v090t\DO328JET_Interior.gltf"), os.path.join(M, "DO328JET_Interior.gltf"), 'b48b2f56', 'd60136cc'),
        (os.path.join(B, r"_export_v090t\DO328JET_Interior.bin"), os.path.join(M, "DO328JET_Interior.bin"), '70a9cdd6', 'bed032cf')]
NEW = []
for s in ('avx', 'stby'):
    for f in ('DO328_%s_ALBD.PNG', 'DO328_%s_COMP.PNG', 'DO328_%s_ALBD.PNG.xml', 'DO328_%s_COMP.PNG.xml'):
        fn = f % s.upper(); NEW.append((os.path.join(B, 'tex', s, fn), os.path.join(TX, fn)))
R = {'pre': []}
for s, d, ms, md in PLAN:
    a, b = md5(s), md5(d); R['pre'].append((os.path.basename(d), a[:8], b[:8]))
    assert a.startswith(ms), 'source md5 %s %s' % (s, a)
    assert b.startswith(md), 'deployed md5 changed %s %s' % (d, b)
for s, d in NEW:
    assert os.path.exists(s), 'missing ' + s
    assert not os.path.exists(d), 'texture already in the package ' + d
os.makedirs(BK, exist_ok=True); R['backup'] = []
for s, d, ms, md in PLAN:
    bp = os.path.join(BK, os.path.basename(d)); shutil.copy2(d, bp); R['backup'].append((bp, md5(bp)[:8]))
R['post'] = []
for s, d, ms, md in PLAN:
    shutil.copy2(s, d); R['post'].append((d, md5(d)[:8], md5(d) == md5(s)))
for s, d in NEW:
    shutil.copy2(s, d); R['post'].append((d, md5(d)[:8], md5(d) == md5(s)))
R['ok'] = all(x[2] for x in R['post'])
json.dump(R, open(os.path.join(B, r"tools\ck\v090\_v090t_deploy_result.json"), 'w'), indent=1)
RESULT = R
