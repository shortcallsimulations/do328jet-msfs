# DO328JET v0.91d deploy - roof hatch, cabin side (the author 10-20: from the cockpit the roof hatch showed the exterior panel and the view
# "zoomed out" when it opened; 10-21 on the step D sheet: "Apply").  The cockpit gets its own hatch lining CKPT_HatchLining (INT_Cockpit,
# M_CkLiner) that rides the exterior hatch clip; the reveal top ring sits 3 mm above the lining face; the LH rack top is clamped below it.
#   -> DO328JET_Interior.gltf / .bin from blender\_export_v091d (background export of main 231f504a, 277 s, no warnings;
#      _v091d_check.py ok: + node
#      CKPT_HatchLining at the HATCH_Roof origin, clip hatch_crew on it only; the only other data change is in the merged nodes
#      cockpit_05 / cockpit_07: reveal top ring (MX_M_CkReveal, 22 verts) -> y 1.193, LH rack top (MX_M_CkRack_SS, 6) -> y 1.083)
#   -> DO328JET_Interior.xml: + component CKPT_HatchLining_Anim (same ANIM_CODE as the exterior DOOR_RoofHatch, so both move together)
#   Exterior NOT deployed (its only change since ext6c is the FUSELAGE UV_TEX map - nothing visible until textures exist).
#   Interior LOD01..04 unchanged (the lining is only seen from the cockpit; LOD00 there).
# BASE: md5 every replaced file must have now - any drift and NOTHING is written.  DRY = True (default): verify only.
# Backups -> blender\_deploy_v091d_backup.  Deploy ONLY on the author's literal 'deploy'.  Needs Build All + sim restart.
#   run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json
DRY = globals().get('DRY', True)
EXP = r"C:\dev\do328jet\blender\_export_v091d"
MD = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
BK = r"C:\dev\do328jet\blender\_deploy_v091d_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\hd\_v091d_deploy_result.json"
F = {  # name: (md5 new = the checked export, md5 base = deployed now)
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
