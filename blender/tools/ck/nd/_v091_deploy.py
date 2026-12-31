# DO328JET v0.91 MODEL deploy (the author 10-21: "Deploy and apply") - one export carries both model changes since v0.90:
#   * roof hatch, cabin side (step D): Interior + CKPT_HatchLining (clip hatch_crew), reveal top ring / LH rack top; Interior XML
#     + component CKPT_HatchLining_Anim (same ANIM_CODE as Exterior DOOR_RoofHatch);
#   * NS5 nose fix: FUS_Fuselage skin ahead of / below the windshields (+7.5 / -4.6 mm), wipers / TAT probe follow (< 1 mm);
#   * Exterior also carries the FUSELAGE texture-set UV map (TEXCOORD_0 on the 57 FUSELAGE objects, untextured - nothing visible).
#   -> DO328JET_Exterior.gltf / .bin + DO328JET_Interior.gltf / .bin from blender\_export_v091e (background export of main b9b4007a;
#      _v091_check.py ok: no nodes added / removed on the Exterior, 32 changed = UV split / TEXCOORD_0 on the FUSELAGE objects,
#      fuselage_00-04 + nose_00 positions (NS5, TAT), FUS_Wiper_L/R translation; Interior + CKPT_HatchLining, cockpit_05 / 07 reveal + rack),
#      DO328JET_Interior.xml (+ hatch component).  Interior LOD01-04 unchanged.
# The night fix (systems.cfg + gauges) has its own script: _stage\_v091n_deploy.py.
# BASE: md5 every replaced file must have now - any drift and NOTHING is written.  DRY = True (default): verify only.
# Backups -> blender\_deploy_v091_backup.  Needs Build All + sim restart.
#   run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json
DRY = globals().get('DRY', True)
EXP = r"C:\dev\do328jet\blender\_export_v091e"
MD = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
BK = r"C:\dev\do328jet\blender\_deploy_v091_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\nd\_v091_deploy_result.json"
F = {  # name: (md5 new = the checked export, md5 base = deployed now)
    'DO328JET_Exterior.gltf': ('5e5e7d47c0d1230f20355a624f2df6b0', 'd08822be624bb60f49bead612ea498d3'),
    'DO328JET_Exterior.bin': ('c6d4822588e4db8b34f6539988d23ccb', '877faad5cc678c909b18ff22c73cb6e3'),
    'DO328JET_Interior.gltf': ('e4b333cbed386ab9cac954faf71d5eaf', '2fccded11662ed9a17ce34d8bd004a08'),
    'DO328JET_Interior.bin': ('79b2db74d5fafd7a01629e9f7143acf2', '1027af0abc372fc85eb1010ee3812b5c'),
}
XML = 'DO328JET_Interior.xml'; XML_BASE = '4553fe4296ff6b792082ebb26d54ab6a'
ANCHOR = '\t\t<!-- ===== document hatch (build_docdoor2'
BLOCK = ('\t\t<!-- ===== roof hatch lining (v0.91d): rides the exterior hatch clip; same code as Exterior DOOR_RoofHatch ===== -->\n'
         '\t\t<Component ID="CKPT_HatchLining_Anim">\n'
         '\t\t\t<UseTemplate Name="ASOBO_GT_Anim_Code">\n'
         '\t\t\t\t<ANIM_NAME>hatch_crew</ANIM_NAME>\n'
         '\t\t\t\t<ANIM_CODE>(A:INTERACTIVE POINT OPEN:5, percent) (L:DO328_ROOF_HATCH, number) max 0 max 100 min</ANIM_CODE>\n'
         '\t\t\t\t<ANIM_LENGTH>100</ANIM_LENGTH>\n'
         '\t\t\t</UseTemplate>\n'
         '\t\t</Component>\n')
def md5b(b): return hashlib.md5(b).hexdigest()
def md5f(p): return md5b(open(p, 'rb').read())
R = {'dry': DRY}; bad = []
for n, (mn, mb) in F.items():
    s, d = os.path.join(EXP, n), os.path.join(MD, n)
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R[n] = {'export': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('export ' + n)
    if hd != mb: bad.append('base ' + n)
xp = os.path.join(MD, XML); xb = open(xp, 'rb').read()
if md5b(xb) != XML_BASE: bad.append('base ' + XML)
xt = xb.decode('utf-8')
if xt.count(ANCHOR) != 1: bad.append('xml anchor count %d' % xt.count(ANCHOR))
if 'CKPT_HatchLining_Anim' in xt: bad.append('xml already has CKPT_HatchLining_Anim')
nl = '\r\n' if '\r\n' in xt else '\n'
newx = xt.replace(ANCHOR, BLOCK.replace('\n', nl) + ANCHOR, 1).encode('utf-8')
R['xml_new_md5'] = md5b(newx); R['xml_new_size'] = len(newx); R['xml_newline'] = repr(nl)
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n in list(F) + [XML]:
        shutil.copy2(os.path.join(MD, n), os.path.join(BK, n)); R['backup'].append((n, md5f(os.path.join(BK, n))[:8]))
    for n in F: shutil.copy2(os.path.join(EXP, n), os.path.join(MD, n))
    with open(xp, 'wb') as f: f.write(newx)
    R['post'] = {n: md5f(os.path.join(MD, n)) == F[n][0] for n in F}
    R['post'][XML] = md5f(xp) == R['xml_new_md5']
    R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
