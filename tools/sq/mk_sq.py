# v1.99SQ manifest + deploy script (cloud): F = {dest: (src, new_md5, base_md5 or None)}, SAME, _v199SQ_deploy.py
#   python3 mk_sq.py <stage md5 json from the device (stage-relative path -> md5)> <out dir>
import json, sys, os
STJ, OUTD = sys.argv[1:3]
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"; TX = AC + r"\texture"; REPO = r"C:\dev\do328jet"
ST = r"C:\dev\do328jet\_stage\v199SQ"
STM = json.load(open(STJ))
BASE = {"DO328JET_Exterior.gltf": "9b6b53a4", "DO328JET_Exterior.bin": "0061d55a",
        "DO328JET_Exterior_LOD01.gltf": "3e1d0304", "DO328JET_Exterior_LOD01.bin": "df5aa609",
        "DO328JET_Exterior_LOD02.gltf": "ae2c9338", "DO328JET_Exterior_LOD02.bin": "32d600d7",
        "DO328JET_Exterior_LOD03.gltf": "94a0435b", "DO328JET_Exterior_LOD03.bin": "eab6f75e",
        "DO328JET_Exterior_LOD04.gltf": "eb6b0e96", "DO328JET_Exterior_LOD04.bin": "51d80fe9",
        "DO328JET_Exterior_LOD05.gltf": "fe607906", "DO328JET_Exterior_LOD05.bin": "291a66c4",
        "DO328JET_Exterior_LOD06.gltf": "c97a0bdf", "DO328JET_Exterior_LOD06.bin": "d29b5ebb",
        "DO328JET_Interior.gltf": "b4551348", "DO328JET_Interior.bin": "55af3db0",
        "DO328JET_Interior_LOD01.gltf": "8e6e44c1", "DO328JET_Interior_LOD01.bin": "1f5d2622",
        "DO328JET_Exterior.xml": "7e00e498"}
TBASE = {"DO328_FUS_NORM.PNG": "f19f44e1", "DO328_WNG_NORM.PNG": "d58577f5", "DO328_TAIL_NORM.PNG": "7ffb97ce", "DO328_NAC_NORM.PNG": "8e1e3d21"}
FULL = json.load(open(os.path.join(os.path.dirname(STJ), 'base_full.json')))   # deployed full md5s, measured on the device
M = {}
for f in BASE:
    k = 'model\\' + f
    if k not in STM: continue                                             # not staged = unchanged (e.g. Interior LOD00)
    if STM[k] == FULL['model\\' + f]: continue
    M[MD + '\\' + f] = [ST + '\\' + k, STM[k], FULL['model\\' + f]]
for f in TBASE:
    k = 'texture\\' + f; M[TX + '\\' + f] = [ST + '\\' + k, STM[k], FULL['texture\\' + f]]
for rel in sorted(k for k in STM if k.startswith('tools\\sq\\')):
    M[REPO + '\\' + rel] = [ST + '\\' + rel, STM[rel], None]
M[REPO + r'\flighttest\v1.99SQ_test.md'] = [ST + r'\v1.99SQ_test.md', STM['v1.99SQ_test.md'], None]
SAME = {MD + r'\DO328JET_Interior.xml': '0241aad1fda5c2cf3a65f6aa0ceede88', MD + r'\model.cfg': 'be5d6dfcf01f1ebe3b8748e2a491d8f2',
        AC + r'\systems.cfg': '3ca81aab0faa9b6a33b427da4eec31fa', AC + r'\flight_model.cfg': '00cffa9dfa17ef1fa6dee36b6cf8c493',
        REPO + r'\blender\msfs_export.py': '6c2afbee818736d3bc07457699fe7172', REPO + r'\blender\tools\ext5\texsets_draft.json': FULL['texsets']}
for f in TBASE: SAME[TX + '\\' + f + '.xml'] = FULL['texture\\' + f + '.xml']
os.makedirs(OUTD, exist_ok=True)
json.dump(M, open(os.path.join(OUTD, 'manifest.json'), 'w'), indent=1); json.dump(SAME, open(os.path.join(OUTD, 'same.json'), 'w'), indent=1)
MAIN_OLD = 'fe19aa30f06d27850d238c17a520b826'; MAIN_NEW = FULL['main_new']
H = r'''# DO328JET v1.99SQ deploy - squawks 2026-11-29 (hyd bay windows, HP air real recess, O2 door hinges, GPU plug, cargo LOD01 textures, nose ridge) + rivet
# re-draw r1 (FUS / WNG / TAIL / NAC normal maps).  On top of v1.99D8.  Model: main fe19aa30 -> _stage\sq\sq_build.py (5be89644) -> candidate
# D:\do328_work\sq\DO328JET_Exterior_sq.blend b6848e25 -> _stage\sq\nose\nose_build.py (9e89cfa0, nose ridge fairing) -> candidate 2
# D:\do328_work\sq\DO328JET_Exterior_sq2.blend 8674f591 (+ .json swap manifest).  Swap the main FIRST (_v112_swap.py, NEW = that candidate, BASE fe19aa30,
# backup D:\do328_work\deploy_backups\_main_pre_sq\DO328JET_Exterior.blend), then this script.  Export _stage\sq\_sq_export.bat (D8 chain,
# repo exporter 6c2afbee, repo texsets) -> a1_append -> cloud tip_a2 -> exterior LODs lodx_r2; interior LOD01 cloud make_lods_v2e (runbsq.sh);
# Exterior.xml cloud xml_sq.py; normal maps cloud riv_d_compose.py / riv_set.py.  Interior.xml / cfgs / exporter / texsets / map .xml unchanged.
# DRY = True (default): verify only.  Live needs the swapped main and the sim closed.  Backup -> D:\do328_work\deploy_backups\_deploy_v199SQ_backup.
#   g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v199SQ"; REPO = r"C:\dev\do328jet"
AC = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
BK = r"D:\do328_work\deploy_backups\_deploy_v199SQ_backup"
MAINF = r"C:\dev\do328jet_model\DO328JET_Exterior.blend"; MAIN_OLD = '%s'; MAIN_NEW = '%s'
OUT = ST + r"\_v199SQ_deploy_result%%s.json" %% ('_dry' if DRY else '')
''' % (MAIN_OLD, MAIN_NEW)
F = 'F = {\n' + ',\n'.join('     r"%s": (r"%s", %r, %r)' % (d, s, n, b) for d, (s, n, b) in M.items()) + '}\n'
SM = 'SAME = {\n' + ',\n'.join('     r"%s": %r' % (p, m) for p, m in SAME.items()) + '}\n'
B = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'deploy_body.py')).read()
open(os.path.join(OUTD, '_v199SQ_deploy.py'), 'w', newline='\n').write(H + F + SM + B)
print(len(M), 'files')
