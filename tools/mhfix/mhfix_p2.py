# DO328JET mesh-health P2 (2026-11-24; the author: "You can go for P1-P4 for now"): service-bay interiors into their own static groups so the
# exporter puts each bay in its own node (o['msfs_group'], as cowl_anim.py did for the under-cowl parts); Exterior.xml then shows each
# group only while its door / panel is open (p2_xml.py).  Jambs, door-seam faces and the O2 discharge indicator stay in 'bays' (seen with
# the door shut).  Geometry untouched.  Background on the P1 review copy, saves the next review copy (+ <out>.json, base_md5 = main).
#   blender -b <src.blend> --python mhfix_p2.py -- <main.blend> <out.blend>
import bpy, sys, json, time, hashlib, traceback
a = sys.argv[sys.argv.index('--') + 1:]; MAINF, OUT = a[0], a[1]
D = bpy.data
R = {'src': D.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': []}
GROUPS = {
    'bay_hyd_a': ['BAY_HydA_Pumps', 'BAY_HydA_Liner', 'BAY_HydA_Reservoir', 'BAY_HydA_Structure', 'BAY_HydA_Accumulators', 'BAY_HydA_GaugeA_Dial',
                  'BAY_HydA_GaugeA_Glass', 'BAY_HydA_GaugeA_Needle', 'BAY_HydA_SightEye', 'BAY_HydA_SightGlass', 'BAY_HydA_SightFluid'],
    'bay_hyd_b': ['BAY_HydB_Pumps', 'BAY_HydB_Liner', 'BAY_HydB_Reservoir', 'BAY_HydB_Structure', 'BAY_HydB_Accumulators', 'BAY_HydB_GaugeB_Dial',
                  'BAY_HydB_GaugeB_Glass', 'BAY_HydB_GaugeB_Needle', 'BAY_HydB_GaugeEP_Dial', 'BAY_HydB_GaugeEP_Glass', 'BAY_HydB_GaugeEP_Needle',
                  'BAY_HydB_SightEye', 'BAY_HydB_SightGlass', 'BAY_HydB_SightFluid'],
    'bay_o2': ['BAY_O2_Bottles', 'BAY_O2_Liner', 'BAY_O2_Structure', 'BAY_O2_ServiceArea', 'BAY_O2_Gauge1_Dial', 'BAY_O2_Gauge1_Glass',
               'BAY_O2_Gauge1_Needle', 'BAY_O2_Gauge2_Dial', 'BAY_O2_Gauge2_Glass', 'BAY_O2_Gauge2_Needle'],
    'bay_brake': ['BAY_Brake_Valves', 'BAY_Brake_Liner'],
    'bay_lpair': ['BAY_LPAir_Connector', 'BAY_LPAir_Recess'],
}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
try:
    R['src_md5'] = md5f(D.filepath); R['base_md5'] = md5f(MAINF); R['groups'] = {}
    for g, names in GROUPS.items():
        tri = 0
        for n in names:
            o = D.objects.get(n)
            if o is None: R['problems'].append('missing ' + n); continue
            if o.animation_data and o.animation_data.action: R['problems'].append('%s is animated' % n); continue
            if o.get('msfs_group'): R['problems'].append('%s already in group %s' % (n, o['msfs_group'])); continue
            if 'EXT_Bays' not in [c.name for c in o.users_collection]: R['problems'].append('%s not in EXT_Bays' % n); continue
            o['msfs_group'] = g; tri += sum(len(p.vertices) - 2 for p in o.data.polygons)
        R['groups'][g] = {'objects': names, 'tris': tri}
    left = sorted(o.name for o in D.collections['EXT_Bays'].all_objects if o.type == 'MESH' and not o.get('msfs_group') and not (o.animation_data and o.animation_data.action))
    R['still_in_bays'] = left
    if R['problems']: raise RuntimeError(str(R['problems']))
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, copy=True)
    R['out'] = OUT; R['new_md5'] = md5f(OUT); R['ok'] = True
except Exception:
    import traceback as tb; R['ok'] = False; R['err'] = tb.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1, default=str); print('MHFIX_P2_DONE', R.get('ok'))
