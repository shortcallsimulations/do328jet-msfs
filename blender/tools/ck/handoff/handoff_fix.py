import bpy, json, sys, os, hashlib
OUT = sys.argv[sys.argv.index('--') + 1:][0]
D = bpy.data; sc = bpy.context.scene
for l in D.libraries:
    if l.filepath.lower().endswith('do328jet_exteriorref.blend'): l.filepath = '//DO328JET_ExteriorRef.blend'
def total(c): return len(c.objects) + sum(total(ch) for ch in c.children)
removed = []
for c in list(sc.collection.children):
    if c.name.startswith('INT_') or c.name.startswith('REF_EXTERIOR'): continue
    if total(c) == 0:
        removed.append(c.name); D.collections.remove(c)
for c in list(D.collections):
    if c.users == 0 and not c.library: removed.append(c.name); D.collections.remove(c)
bpy.ops.wm.save_mainfile(compress=True)
p = D.filepath; h = hashlib.md5(open(p, 'rb').read()).hexdigest()
R = {'libs': [(l.name, l.filepath) for l in D.libraries], 'removed_collections': removed, 'top': [c.name for c in sc.collection.children], 'md5': h, 'mb': round(os.path.getsize(p) / 2 ** 20, 1)}
json.dump(R, open(OUT, 'w'), indent=1); print('HFIX', R)
