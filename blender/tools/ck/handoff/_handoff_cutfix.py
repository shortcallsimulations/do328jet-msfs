# Hand-off package fix (2026-11-12): the split left out the boolean cutters of four cabin objects (they live in CUT_* collections
# outside INT_), so in the hand-off .blend the cabin lining had no window / door openings and the partitions lost their door cuts.
# Appends the cutters from the main file (hidden, wireframe, as in main), relinks the modifiers, saves the hand-off file
# (backup made by the caller), and dumps evaluated face counts of every interior object for a compare against main.
# usage: blender -b DO328JET_Interior_Handoff.blend --factory-startup --python _handoff_cutfix.py -- <main.blend> <out.json> <save 0|1>
#        blender -b <main.blend> --factory-startup --python _handoff_cutfix.py -- COUNT <out.json> <keep_list.json>
import bpy, sys, json, os
a = sys.argv[sys.argv.index('--') + 1:]
D = bpy.data
def counts(names):
    dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for n in names:
        o = D.objects.get(n)
        if o and o.type == 'MESH' and o.library is None:
            try: out[n] = len(o.evaluated_get(dg).data.polygons)
            except Exception as e: out[n] = 'err %r' % (e,)
    return out
if a[0] == 'COUNT':
    names = [r['object'] for r in json.load(open(a[2], encoding='utf-8'))]
    json.dump(counts(names), open(a[1], 'w'), indent=0); print('COUNT_DONE'); sys.exit(0)
MAIN, OUTJ, SAVE = a[0], a[1], a[2] == '1'
FIX = {('CAB_Liner', 'Openings'): ('COLL', 'CUT_Cabin'), ('CAB_PartitionFwdTrim', 'FCD_Notch'): ('OBJ', 'CUT_FCD_Notch'),
       ('CAB_PartitionFwd', 'Door'): ('OBJ', 'CAB_PartitionFwd_cut'), ('CAB_PartitionAft', 'Door'): ('OBJ', 'CAB_PartitionAft_cut'),
       ('CAB_PartitionAft', 'LavStep'): ('OBJ', 'CAB_PartitionAft_LavStep')}
R = {'before': {}, 'missing_ops': [], 'appended': [], 'after': {}}
interior = [o.name for o in D.objects if o.type == 'MESH' and o.library is None]
R['before'] = {k: v for k, v in counts([k for k, _ in FIX]).items()}
# every boolean in the file with an empty operand
for o in D.objects:
    if o.library: continue
    for m in getattr(o, 'modifiers', []):
        if m.type == 'BOOLEAN' and m.show_render and ((m.operand_type == 'OBJECT' and m.object is None) or (m.operand_type == 'COLLECTION' and (m.collection is None or len(m.collection.all_objects) == 0))):
            R['missing_ops'].append([o.name, m.name, m.operand_type])
# cutters to bring over from main
need = set()
with D.libraries.load(MAIN, link=False) as (src, dst):
    main_objs = set(src.objects)
cut_cabin = [n for n in main_objs if n.startswith('CUTC_')]
need |= set(cut_cabin) | {v[1] for v in FIX.values() if v[0] == 'OBJ'}
need = sorted(n for n in need if n in main_objs and n not in D.objects)
with D.libraries.load(MAIN, link=False) as (src, dst):
    dst.objects = need
hold = D.collections.get('HANDOFF_CUTTERS (hidden, not exported)') or D.collections.new('HANDOFF_CUTTERS (hidden, not exported)')
if hold.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(hold)
cc = D.collections.get('CUT_Cabin')
if cc is None: cc = D.collections.new('CUT_Cabin')
if cc.name not in hold.children: hold.children.link(cc)
for o in dst.objects:
    if o is None: continue
    o.parent = None
    (cc if o.name.startswith('CUTC_') else hold).objects.link(o)
    o.hide_render = True; o.display_type = 'WIRE'; R['appended'].append(o.name)
for (on, mn), (kind, tn) in FIX.items():
    o = D.objects.get(on); m = o.modifiers.get(mn) if o else None
    if m is None: R.setdefault('fix_missing', []).append([on, mn]); continue
    if kind == 'COLL': m.collection = cc
    else: m.object = D.objects.get(tn)
R['after'] = counts([k for k, _ in FIX])
R['all_counts'] = counts(interior)
txt = D.texts.get('HANDOFF_README')
if txt and 'HANDOFF_CUTTERS' not in txt.as_string():
    txt.write('\n\nHANDOFF_CUTTERS (hidden, not exported): boolean cutters for CAB_Liner (window / door openings, collection CUT_Cabin) and the\n'
              'forward / aft partitions. They are not part of the interior; keep them hidden. Names starting CUT stay out of the export.\n')
if SAVE: bpy.ops.wm.save_mainfile()
R['saved'] = SAVE; R['file'] = D.filepath
json.dump(R, open(OUTJ, 'w'), indent=1); print('CUTFIX_DONE')
