# fill the v1.46.2 deploy template: new md5s from the staged files (cloud copies = device copies), base md5s = deployed v1.46.1
import json, hashlib, sys
def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()
B = json.load(open('/tmp/claude-0/lod/base1462.json'))
E = '/mnt/user-data/uploads/do328jet/_stage/v1462/exp1462/'; L = '/tmp/claude-0/lod/san1462/'
rows = []
for n in ['DO328JET_Interior.gltf', 'DO328JET_Interior.bin']:
    rows.append("     MD + r'\\%s': (E + r'\\%s', '%s', '%s')," % (n, n, md5(E + n), B[n]))
for i in range(1, 5):
    for e in ('gltf', 'bin'):
        n = 'DO328JET_Interior_LOD0%d.%s' % (i, e); rows.append("     MD + r'\\%s': (L + r'\\%s', '%s', '%s')," % (n, n, md5(L + n), B[n]))
t = open('/home/claude/do328/v1461/dep/deploy_tmpl_v1461.py').read()
head = '''# DO328JET v1.46.2 deploy - pedestal flood light 2LA006672-00 rev C (the author: "Build and deploy nice job"):
#   unit recessed in a black pocket (lens head's knob-side edge flush with the overhead), knob centred on the datasheet collar, OFF label,
#   navy faceplate + screws, wedge lens head (15.5 deg beam), OH_Console back plate opened behind the pocket.
#   - Main .blend ef351ac1 (v1.46.1) -> DO328JET_Exterior_v1462_new.blend 60d2d17e (tools\\ck\\v1462\\_v1462_build.py; swap with _v112_swap.py after)
#   - Interior export D:\\do328_work\\export\\_export_v1462 -> gltf_sanitize (188 pre-existing welded-degenerate tris / 30 prims removed, re-run 0)
#     -> _stage\\v1462\\exp1462; LOD01-04 (cloud, from the sanitized interior) sanitized -> _stage\\v1462\\lod1462
#   - No cfg / XML change (node names / clips unchanged: 1513 nodes / 623 control clips as v1.46.1): Build All + restart.
# DRY = True (default): verify only.  Backups -> D:\\do328_work\\deploy_backups\\_deploy_v1462_backup.
'''
body = t[t.index('import os, shutil'):]
body = body.replace('v1461', 'v1462').replace('exp1461', 'exp1462').replace('lod1461', 'lod1462').replace('changed since v1.46', 'changed since v1.46.1')
body = body.replace('@@F@@', '\n'.join(rows))
open('/mnt/user-data/outputs/v1462/_v1462_deploy.py', 'w').write(head + body)
print('\n'.join(rows))
