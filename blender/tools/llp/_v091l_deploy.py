# DO328JET v0.91l MODEL deploy (the author 10-21: "Go ahead and deploy the landing light fix") - Exterior only.
#   Landing-light UV patch on the main file (e93a2f31, backup backups\DO328JET_Exterior_pre_llp.blend): 88 FUS_Fuselage faces hidden inside
#   the belly fairing / behind the lamp wells moved to the hidden pack in UV_TEX.  Export blender\_export_v091l (background, 266 s, no
#   warnings); _v091l_check: no nodes / animations added / removed / changed, Exterior changes only fuselage_01 (TEXCOORD_0 + vertex
#   split: +32 verts, identical triangle set) and fuselage_02 (TEXCOORD_0, index order); Interior identical to the deployed one (not copied).
#   Nothing visible changes in the sim (the FUSELAGE set is still untextured) - the UVs matter for the coming texture.
# BASE: md5 every replaced file must have now - any drift and NOTHING is written.  DRY = True (default): verify only.
# Backups -> blender\_deploy_v091l_backup.  Needs Build All (package) + sim restart to load.
#   run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json
DRY = globals().get('DRY', True)
EXP = r"C:\dev\do328jet\blender\_export_v091l"
MD = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
BK = r"C:\dev\do328jet\blender\_deploy_v091l_backup"
OUT = r"C:\dev\do328jet\blender\tools\llp\_v091l_deploy_result%s.json" % ('_dry' if DRY else '')
F = {  # name: (md5 new = the checked export, md5 base = deployed now)
    'DO328JET_Exterior.gltf': ('9572456265f8f779f0645484fa9c12d3', '5e5e7d47c0d1230f20355a624f2df6b0'),
    'DO328JET_Exterior.bin': ('88e0e0b98cbbc8b2dd42ce69d733f20d', 'c6d4822588e4db8b34f6539988d23ccb'),
}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY}; bad = []
for n, (mn, mb) in F.items():
    s, d = os.path.join(EXP, n), os.path.join(MD, n)
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R[n] = {'export': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('export ' + n)
    if hd != mb: bad.append('base ' + n)
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n in F:
        shutil.copy2(os.path.join(MD, n), os.path.join(BK, n)); R['backup'].append((n, md5f(os.path.join(BK, n))[:8]))
    for n in F: shutil.copy2(os.path.join(EXP, n), os.path.join(MD, n))
    R['post'] = {n: md5f(os.path.join(MD, n)) == F[n][0] for n in F}
    R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
