# v1.78 probe (read-only, background): decal / floor / cargo objects in a .blend - collections (EXT / INT), props, materials, texset membership
#   blender -b <blend> --python probe_rev.py -- <texsets.json> <out.json>
import bpy, sys, json
a = sys.argv[sys.argv.index('--') + 1:]; TS, OUT = a[0], a[1]
D = bpy.data; ts = json.load(open(TS)); inset = {}
for k, v in ts.items():
    for n in v.get('objects', []) if isinstance(v.get('objects'), list) else []: inset.setdefault(n, []).append(k)
def colls(o):
    out = set()
    for top in ('EXT', 'EXT_Details', 'INT_Cabin', 'INT_Cockpit'):
        c = D.collections.get(top)
        if c and o.name in c.all_objects: out.add(top)
    return sorted(out)
def props(o): return {k: (list(o[k]) if hasattr(o[k], '__len__') and not isinstance(o[k], str) else (o[k] if isinstance(o[k], (int, float, str)) else str(o[k]))) for k in o.keys() if not k.startswith('_')}
R = {'file': D.filepath, 'decal_objs': {}, 'floor': {}, 'cargo': {}, 'mats': {}}
for o in D.objects:
    if o.type != 'MESH': continue
    ms = [s.material.name if s.material else None for s in o.material_slots]
    if 'M_CabDecal' in ms or 'M_ExitPlacards' in ms or any(m and 'Picto' in m for m in ms):
        R['decal_objs'][o.name] = {'colls': colls(o), 'mats': ms, 'props': props(o), 'texsets': inset.get(o.name, []), 'hide_render': o.hide_render, 'uv': [u.name for u in o.data.uv_layers]}
for n in ['CAB_Floor', 'BAG_Floor', 'CAB_SeatTracks', 'CAB_SeatTrack_L11D', 'CAB_GalleyFloorPlate', 'CAB_FCD_Sill', 'BAG_DoorSill', 'CAB_MainDoorSill']:
    o = D.objects.get(n)
    if o: R['floor'][n] = {'colls': colls(o), 'mats': [s.material.name if s.material else None for s in o.material_slots], 'props': props(o), 'texsets': inset.get(n, []), 'hide_render': o.hide_render, 'uv': [u.name for u in o.data.uv_layers]}
for n in ['BAG_Lining', 'BAG_Walls', 'BAG_Ceiling', 'BAG_Jamb']:
    o = D.objects.get(n)
    if o: R['cargo'][n] = {'colls': colls(o), 'mats': [s.material.name if s.material else None for s in o.material_slots], 'props': props(o), 'texsets': inset.get(n, []), 'hide_render': o.hide_render, 'uv': [u.name for u in o.data.uv_layers]}
used = set()
for d in (R['decal_objs'], R['floor'], R['cargo']):
    for v in d.values(): used |= {m for m in v['mats'] if m}
for mn in sorted(used):
    m = D.materials[mn]
    R['mats'][mn] = {'props': {k: str(m[k]) for k in m.keys() if not k.startswith('_')}, 'diffuse': [round(x, 4) for x in m.diffuse_color], 'users': m.users,
                     'nodes': [n.type for n in m.node_tree.nodes] if m.use_nodes and m.node_tree else None,
                     'imgs': [n.image.filepath for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image] if m.use_nodes and m.node_tree else None}
json.dump(R, open(OUT, 'w'), indent=1); print('PROBE_DONE')
