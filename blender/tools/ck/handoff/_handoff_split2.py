# Hand-off package v2 split (2026-11-12, the author: "you can also split the cockpit and the cabin").  Runs on the combined v2 file.
# Side of an object = name prefix of its top parent (CKPT_ / GS_ / OH_ -> cockpit, CAB_ / BAG_ / INT_ -> cabin).
#   ref     : adds collections REF_COCKPIT (CKPT_ / GS_ / OH_ objects) and REF_CABIN (CAB_ / BAG_ / INT_ objects) with fake users and
#             saves the combined file as DO328JET_InteriorRef.blend (read-only reference for the two halves)
#   cockpit : keeps the cockpit half, removes the cabin half (+ the cabin's boolean cutters), links REF_CABIN from
#             //DO328JET_InteriorRef.blend as a read-only instance, saves DO328JET_Cockpit_Handoff.blend
#   cabin   : the other way round -> DO328JET_Cabin_Handoff.blend (keeps HANDOFF_CUTTERS)
# Checks: no kept object parented to / constrained by / modifier-linked to a removed one; evaluated face counts of every kept
# object = main (count_main.json).  Writes <mode>_result.json and the half's keep list.
# usage: blender -b <combined v2 .blend> --factory-startup --python _handoff_split2.py -- <mode> <dir> <count_main.json> <keep_list_v2.json>
import bpy, sys, os, json, csv
a = sys.argv[sys.argv.index('--') + 1:]; MODE, DIR, CMJ, KLJ = a
D = bpy.data; R = {'mode': MODE, 'problems': []}
CK = ('CKPT_', 'GS_', 'OH_'); CB = ('CAB_', 'BAG_', 'INT_')
HC = D.collections.get('HANDOFF_CUTTERS (hidden, not exported)')
CUTS = set(o.name for o in HC.all_objects) if HC else set()        # incl. CAB_PartitionFwd_cut / _Aft_cut / _Aft_LavStep
loc = [o for o in D.objects if o.library is None and o.type in ('MESH', 'CURVE', 'EMPTY') and not o.name.startswith(('CUT', 'REF_'))
       and o.name not in CUTS and o.instance_type != 'COLLECTION']
LN = set(o.name for o in loc)
def root(o):                                             # a part goes with its top parent (CKPT_FCD_Knob rides on CAB_FCD_Door)
    while o.parent is not None and o.parent.name in LN: o = o.parent
    return o
ck = [o for o in loc if root(o).name.startswith(CK)]; cb = [o for o in loc if root(o).name.startswith(CB)]
other = [o.name for o in loc if not root(o).name.startswith(CK + CB)]
R['moved_by_parent'] = sorted(o.name for o in loc if o.name.startswith(CK) != root(o).name.startswith(CK))
R['n_ck'], R['n_cb'], R['other'] = len(ck), len(cb), other[:20]
if MODE == 'ref':
    for nm, objs in (('REF_COCKPIT', ck), ('REF_CABIN', cb)):
        c = D.collections.get(nm) or D.collections.new(nm); c.use_fake_user = True
        for o in objs:
            if o.name not in c.objects: c.objects.link(o)
    t = D.texts.get('HANDOFF_README')
    if t: t.write('\n\nTHIS FILE IS THE READ-ONLY INTERIOR REFERENCE (DO328JET_InteriorRef.blend). Work in DO328JET_Cockpit_Handoff.blend\n'
                  'and DO328JET_Cabin_Handoff.blend; each links the other half from here.\n')
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR, 'DO328JET_InteriorRef.blend'), relative_remap=True)
    R['saved'] = os.path.join(DIR, 'DO328JET_InteriorRef.blend')
else:
    keep, drop, refname, fname = (ck, cb, 'REF_CABIN', 'DO328JET_Cockpit_Handoff.blend') if MODE == 'cockpit' else (cb, ck, 'REF_COCKPIT', 'DO328JET_Cabin_Handoff.blend')
    dropn = set(o.name for o in drop)
    keepn = set(o.name for o in keep)
    for o in drop:
        if o.parent and o.parent.name in keepn: R['problems'].append('child %s of kept %s' % (o.name, o.parent.name))
    for o in keep:
        if o.parent and o.parent.name in dropn: R['problems'].append('parent %s -> %s' % (o.name, o.parent.name))
        for m in getattr(o, 'modifiers', []):
            for at in ('object', 'target', 'mirror_object', 'offset_object'):
                t = getattr(m, at, None)
                if t is not None and t.name in dropn: R['problems'].append('modifier %s.%s -> %s' % (o.name, m.name, t.name))
            if m.type == 'BOOLEAN' and m.operand_type == 'COLLECTION' and m.collection:
                if any(x.name in dropn for x in m.collection.all_objects): R['problems'].append('bool coll %s.%s' % (o.name, m.name))
        for cn in getattr(o, 'constraints', []):
            t = getattr(cn, 'target', None)
            if t is not None and t.name in dropn: R['problems'].append('constraint %s -> %s' % (o.name, t.name))
    if not R['problems']:
        for o in list(drop):
            me = o.data; D.objects.remove(o, do_unlink=True)
            if me is not None and getattr(me, 'users', 1) == 0 and isinstance(me, bpy.types.Mesh): D.meshes.remove(me)
        if MODE == 'cockpit' and HC:                           # the cutters serve cabin objects; keep any a cockpit object still uses
            used = set()
            for o in keep:
                for m in getattr(o, 'modifiers', []):
                    if m.type == 'BOOLEAN':
                        if m.operand_type == 'OBJECT' and m.object: used.add(m.object.name)
                        if m.operand_type == 'COLLECTION' and m.collection: used |= set(x.name for x in m.collection.all_objects)
            R['cutters_kept'] = sorted(used & CUTS)
            if not (used & CUTS):
                for o in list(HC.all_objects): D.objects.remove(o, do_unlink=True)
                for c in list(HC.children_recursive): D.collections.remove(c)
                D.collections.remove(HC)
        for c in [c for c in D.collections if c.library is None and c.name.startswith(('INT_', 'OH_')) and len(c.all_objects) == 0 and len(c.children) == 0]:
            D.collections.remove(c)
        lib = os.path.join(DIR, 'DO328JET_InteriorRef.blend')
        with D.libraries.load(lib, link=True, relative=True) as (src, dst):
            dst.collections = [refname]
        rc = dst.collections[0]
        hold = D.collections.new('%s_LINKED (read-only)' % refname); bpy.context.scene.collection.children.link(hold)
        inst = D.objects.new('%s_Instance' % refname, None); inst.instance_type = 'COLLECTION'; inst.instance_collection = rc
        hold.objects.link(inst)
        t = D.texts.get('HANDOFF_README')
        if t: t.write('\n\nSPLIT FILE (%s): this file holds only the %s. The %s is linked read-only from //DO328JET_InteriorRef.blend\n'
                      '(collection %s) so you can see the joins; the exterior is linked from //DO328JET_ExteriorRef.blend. Keep all four\n'
                      'files in one folder.\n' % (fname, MODE, 'cabin' if MODE == 'cockpit' else 'cockpit', '%s_LINKED (read-only)' % refname))
        # checks
        cm = json.load(open(CMJ)); dg = bpy.context.evaluated_depsgraph_get(); diff = []
        for o in D.objects:
            if o.library is None and o.type == 'MESH' and o.name in cm:
                n = len(o.evaluated_get(dg).data.polygons)
                if n != cm[o.name]: diff.append((o.name, cm[o.name], n))
        R['face_diffs'] = diff[:20]; R['n_face_diffs'] = len(diff)
        R['local_interior'] = sum(1 for o in D.objects if o.library is None and o.name.startswith(CK + CB))
        rows = [r for r in json.load(open(KLJ, encoding='utf-8')) if r['object'] in keepn]
        base = os.path.join(DIR, 'handoff_keep_list_%s' % MODE)
        json.dump(rows, open(base + '.json', 'w', encoding='utf-8'), indent=1)
        with open(base + '.csv', 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f); keys = list(rows[0].keys()); w.writerow(keys)
            for r in rows: w.writerow([r[k] if not isinstance(r[k], list) else ' '.join('%.4f' % v for v in r[k]) for k in keys])
        R['keep_rows'] = len(rows); R['keep'] = sum(r['handoff'] == 'KEEP' for r in rows); R['free'] = sum(r['handoff'] == 'FREE' for r in rows)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR, fname), relative_remap=True)
        R['saved'] = os.path.join(DIR, fname)
        R['libs'] = [(l.name, l.filepath) for l in D.libraries]
json.dump(R, open(os.path.join(DIR, '_split2_%s_result.json' % MODE), 'w'), indent=1); print('SPLIT2_DONE', MODE, R['problems'][:5])
