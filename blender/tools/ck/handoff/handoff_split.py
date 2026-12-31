"""handoff_split.py (BACKGROUND, never saves the main file): interior hand-off package for a 3D artist (the author 2026-11-11: "I'll also take
the split and spec just in case").
  ext : main minus the interior and the reference / bake / cutter objects -> <out>/DO328JET_ExteriorRef.blend (one collection
        HANDOFF_EXTERIOR holding every exterior object), compressed.
  int : main minus the exterior and the reference / bake / cutter objects; the exterior LINKED back from DO328JET_ExteriorRef.blend as a
        collection instance (read-only reference); every interior object tagged handoff = KEEP / FREE (+ viewport colour) from the
        exported interior glTF (named nodes = kept by the sim: XML node ids, clip targets, click spots, lit states) and the Interior XML;
        README text block; images packed -> <out>/DO328JET_Interior_Handoff.blend + <out>/handoff_keep_list.json / .csv.
usage: blender -b <main.blend> --factory-startup --python handoff_split.py -- ext|int <out_dir> [<interior.gltf> <Interior.xml> <xml_vis_emis.json>]"""
import bpy, sys, os, json, re, hashlib, csv, time
a = sys.argv[sys.argv.index('--') + 1:]; MODE, OUTD = a[0], a[1]
os.makedirs(OUTD, exist_ok=True)
D = bpy.data; sc = bpy.context.scene
JUNK = re.compile(r'^(CUT|BAKE_|REF_|BP_|PrevCam|CmpCam|SW5_|SQ_)')
INTC = set()
def _walk(c):
    INTC.add(c.name)
    for ch in c.children: _walk(ch)
for _c in D.collections:
    if _c.name.startswith('INT_'): _walk(_c)
def in_int(o): return any(c.name in INTC for c in o.users_collection)   # INT_ collections and everything nested under them (OH_* panels)
def junk(o): return bool(JUNK.match(o.name)) or any(c.name.startswith(('REF_', 'BAKE_', 'BP_')) for c in o.users_collection)
R = {'mode': MODE, 'src': D.filepath, 't': time.strftime('%Y-%m-%d %H:%M')}
if MODE == 'ext':
    rm = [o for o in D.objects if in_int(o) or junk(o)]
    for o in rm: D.objects.remove(o, do_unlink=True)
    hc = D.collections.new('HANDOFF_EXTERIOR'); sc.collection.children.link(hc)
    for o in list(D.objects):
        if o.name not in hc.objects: hc.objects.link(o)
    for _ in range(3): D.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    R['objects'] = len(D.objects)
    out = os.path.join(OUTD, 'DO328JET_ExteriorRef.blend')
    bpy.ops.wm.save_as_mainfile(filepath=out, copy=True, compress=True, relative_remap=True)
else:
    GL, XML, VE = a[2], a[3], a[4]
    g = json.load(open(GL, encoding='utf-8')); gn = [n.get('name') for n in g['nodes']]
    batch = {n for n in gn if re.match(r'^(cockpit|misc|cabin)_\d\d$', n or '')}
    named = set(gn) - batch
    targets = {}
    for an in g.get('animations', []):
        for c in an['channels']: targets.setdefault(gn[c['target']['node']], set()).add(an['name'])
    x = open(XML, encoding='utf-8', errors='replace').read()
    xml_nodes = set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', x))
    ve = json.load(open(VE)); vis = set(ve.get('visibility', [])); emi = set(ve.get('emissive', []))
    rm = [o for o in D.objects if (not in_int(o)) or junk(o)]
    for o in rm: D.objects.remove(o, do_unlink=True)
    def anc(o):
        p = o.parent
        while p is not None:
            if p.name in named: return p.name
            p = p.parent
        return None
    rows = []; nk = nf = 0
    for o in D.objects:
        if o.type not in ('MESH', 'EMPTY'): continue
        why = []
        if o.name in named: why.append('own node')
        if o.name in xml_nodes: why.append('XML mouse / node id')
        if o.name in targets: why.append('animated: ' + ','.join(sorted(targets[o.name]))[:120])
        if 'Click' in o.name: why.append('click spot')
        if o.name in vis: why.append('XML visibility')
        if o.name in emi: why.append('XML emissive')
        p = anc(o)
        if p and not why: why.append('merged into kept node ' + p)
        keep = bool(why)
        o['handoff'] = 'KEEP' if keep else 'FREE'
        o.color = (0.95, 0.35, 0.25, 1.0) if keep else (0.35, 0.80, 0.40, 1.0)
        if keep: nk += 1
        else: nf += 1
        mw = o.matrix_world
        rows.append({'object': o.name, 'handoff': o['handoff'], 'why': '; '.join(why), 'parent': o.parent.name if o.parent else '',
                     'collection': o.users_collection[0].name if o.users_collection else '', 'type': o.type,
                     'pivot_BL_STA_WL': [round(mw[0][3], 4), round(mw[1][3], 4), round(mw[2][3], 4)], 'faces': len(o.data.polygons) if o.type == 'MESH' else 0})
    # link the exterior reference (read-only)
    ref = os.path.join(OUTD, 'DO328JET_ExteriorRef.blend')
    with D.libraries.load(ref, link=True, relative=True) as (src, dst):
        dst.collections = [c for c in src.collections if c == 'HANDOFF_EXTERIOR']
    rc = D.collections.new('REF_EXTERIOR_LINKED (read-only)'); sc.collection.children.link(rc)
    for c in dst.collections:
        if c is None: continue
        inst = D.objects.new('REF_Exterior_Instance', None); inst.instance_type = 'COLLECTION'; inst.instance_collection = c
        inst.hide_select = True; rc.objects.link(inst)
    for _ in range(3): D.orphans_purge(do_local_ids=True, do_linked_ids=False, do_recursive=True)
    imgs = []
    for im in D.images:
        if im.source == 'FILE' and im.filepath and not im.packed_file:
            try: im.pack(); imgs.append((im.name, 'packed'))
            except Exception as e: imgs.append((im.name, 'NOT packed: %s' % e))
    txt = D.texts.new('HANDOFF_README')
    txt.write(open(os.path.join(OUTD, 'HANDOFF_README.txt'), encoding='utf-8').read() if os.path.exists(os.path.join(OUTD, 'HANDOFF_README.txt')) else 'See the hand-off spec.')
    R.update({'keep': nk, 'free': nf, 'objects': len(D.objects), 'images': imgs, 'named_nodes': len(named), 'xml_nodes': len(xml_nodes), 'clip_targets': len(targets)})
    json.dump(rows, open(os.path.join(OUTD, 'handoff_keep_list.json'), 'w'), indent=1)
    with open(os.path.join(OUTD, 'handoff_keep_list.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['object', 'handoff', 'why', 'parent', 'collection', 'type', 'pivot_BL', 'pivot_STA', 'pivot_WL', 'faces'])
        for r in sorted(rows, key=lambda r: (r['handoff'], r['object'])): w.writerow([r['object'], r['handoff'], r['why'], r['parent'], r['collection'], r['type']] + r['pivot_BL_STA_WL'] + [r['faces']])
    out = os.path.join(OUTD, 'DO328JET_Interior_Handoff.blend')
    bpy.ops.wm.save_as_mainfile(filepath=out, copy=True, compress=True, relative_remap=True)
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R['out'] = out; R['md5'] = md5(out); R['mb'] = round(os.path.getsize(out) / 2 ** 20, 1)
json.dump(R, open(os.path.join(OUTD, 'handoff_%s.json' % MODE), 'w'), indent=1); print('HANDOFF', MODE, json.dumps(R)[:1500])
