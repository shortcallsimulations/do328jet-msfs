# v0.89 deploy (run in Blender only after the author's OK): Interior .gltf / .bin from _export_v089, the patched Interior XML and Stby.js.
# Exterior byte-identical to v0.88 -> not redeployed.  Checks source md5s and that the deployed files are still the v0.88 ones, backs
# them up to blender\_deploy_v089_backup, copies, verifies md5s -> tools\ck\v089\_v089_deploy_result.json.
import os, shutil, hashlib, json
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
B = r"C:\dev\do328jet\blender"; M = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
H = r"C:\dev\msfs\DO328-Jet\PackageSources\html_ui\Pages\VCockpit\Instruments\DO328\Stby"
BK = os.path.join(B, "_deploy_v089_backup")
PLAN = [  # (source, deployed file, source md5, md5 prefix of the deployed v0.88 file)
    (os.path.join(B, r"_export_v089\DO328JET_Interior.gltf"), os.path.join(M, "DO328JET_Interior.gltf"), 'b2a550771656ae55ae49d8ece16c5da4', 'f7ec6094'),
    (os.path.join(B, r"_export_v089\DO328JET_Interior.bin"), os.path.join(M, "DO328JET_Interior.bin"), '0592dc2b1fdb8c53e2da02a3a59bc3d9', 'e8100997'),
    (os.path.join(B, r"tools\ck\v089\DO328JET_Interior_v089.xml"), os.path.join(M, "DO328JET_Interior.xml"), '4553fe4296ff6b792082ebb26d54ab6a', 'd1bd9bc6'),
    (os.path.join(B, r"tools\ck\v089\Stby_v089.js"), os.path.join(H, "Stby.js"), '136366d5bd8b8dc475f9ea6b900f525c', 'c30ac5ba')]
R = {'pre': [], 'ok': False}
for s, d, ms, md in PLAN:
    a, b = md5(s), md5(d)
    R['pre'].append((os.path.basename(d), a[:8], b[:8]))
    assert a == ms, 'source md5 %s %s' % (s, a)
    assert b.startswith(md), 'deployed md5 changed %s %s' % (d, b)
os.makedirs(BK, exist_ok=True)
R['backup'] = []
for s, d, ms, md in PLAN:
    bp = os.path.join(BK, os.path.basename(d)); shutil.copy2(d, bp); R['backup'].append((bp, md5(bp)[:8]))
R['post'] = []
for s, d, ms, md in PLAN:
    shutil.copy2(s, d); R['post'].append((d, md5(d) == ms))
R['ok'] = all(v for _, v in R['post'])
json.dump(R, open(os.path.join(B, r"tools\ck\v089\_v089_deploy_result.json"), 'w'), indent=1)
RESULT = R
