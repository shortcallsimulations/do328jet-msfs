import sys, hashlib, os
def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()
E = '/tmp/claude-0/lod/exp146'; L = '/tmp/claude-0/lod/out146'
new = {'DO328JET_Interior.gltf': md5(E + '/DO328JET_Interior.gltf'), 'DO328JET_Interior.bin': md5(E + '/DO328JET_Interior.bin')}
for k in range(1, 5):
    for ext in ('gltf', 'bin'):
        f = 'DO328JET_Interior_LOD%02d.%s' % (k, ext); new[f] = md5('/tmp/claude-0/lod/san146/' + f)
base = {'DO328JET_Interior.gltf': '37c034ebd1ec1d559bc57cca8be7a5ae', 'DO328JET_Interior.bin': 'cc13fb512e093068ca6d8525b90a23ea',
        'DO328JET_Interior_LOD01.gltf': '2045d5a82980cc44eb19d3f02ba2cd0d', 'DO328JET_Interior_LOD01.bin': '35e1918fef4e2ac678506c7f072994e5',
        'DO328JET_Interior_LOD02.gltf': '7724cc28ee30b00f0970330a62849ba3', 'DO328JET_Interior_LOD02.bin': '1a231d3191af40d2b0c939f8ec446f3f',
        'DO328JET_Interior_LOD03.gltf': 'fd04666a98666c5f091cc05922061f40', 'DO328JET_Interior_LOD03.bin': 'ae7c5e9ea99c607409e7b30ed4ac0efa',
        'DO328JET_Interior_LOD04.gltf': '2a5b8482d428fc068433feee7e1c06cd', 'DO328JET_Interior_LOD04.bin': '4c7c993fbea6a2c130bdc0bd0aeadd86'}
rows = []
for f in base:
    src = ("E + r'\\%s'" if 'LOD' not in f else "L + r'\\%s'") % f
    rows.append("     MD + r'\\%s': (%s, '%s', '%s')," % (f, src, new[f], base[f]))
T = open('deploy_tmpl.py').read().replace('@@F@@', '\n'.join(rows))
open('/mnt/user-data/outputs/v146/_v146_deploy.py', 'w').write(T); print('\n'.join(rows))
