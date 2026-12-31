import bpy, sys, json, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = argv[0]; MODE = argv[1]
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
m = D.materials['M_SightClear']
info = {'use_nodes': m.use_nodes, 'nodes': [n.bl_idname for n in m.node_tree.nodes] if m.node_tree else None, 'srm': m.surface_render_method}
o = D.objects['DOOR_HydA_L']
info['slot_links'] = [s.link for s in o.material_slots]
if MODE == 'redblend':
    x = D.materials.new('REDB'); x.use_nodes = True; p = x.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (1, 0, 0, 1); p.inputs['Alpha'].default_value = 0.5; x.surface_render_method = 'BLENDED'; x.use_backface_culling = False
    gi = [s.material.name for s in o.material_slots].index('M_SightClear'); o.material_slots[gi].material = x
if MODE.startswith('tv'):
    exec(compile(open(r"C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5.py").read().split("sc.render.engine = ")[0].replace("a = sys.argv[sys.argv.index('--') + 1:]; MAPS, OUT, TAG, VJ = a[0], a[1], a[2], a[3]; os.makedirs(OUT, exist_ok=True)", "a = [r'D:\\do328_work\\v1494b\\maps', r'D:\\do328_work\\v1494c', 'x', 'x', 'all', 'own']; MAPS, OUT, TAG, VJ = a[0], a[1], a[2], a[3]"), 'tv', 'exec'))
    o = D.objects['DOOR_HydA_L']; OUT = argv[0]
    if MODE.startswith('tvred'):
        fm = D.materials['FLAT_M_SightClear']; fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (1, 0, 0, 1)
    if MODE == 'tvnodisc':
        import bmesh
        gi = [s_.material.name for s_ in o.material_slots].index('FLAT_M_SightClear')
        bmz = bmesh.new(); bmz.from_mesh(o.data); bmesh.ops.delete(bmz, geom=[f for f in bmz.faces if f.material_index == gi], context='FACES'); bmz.to_mesh(o.data); bmz.free()
    near = []
    Hc = Vector((1.3727, 11.5545, 1.5508))
    for ob in D.objects:
        if ob.type != 'MESH' or ob.hide_render: continue
        try:
            bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        except Exception: continue
        lo = Vector([min(b[i] for b in bb) for i in range(3)]); hi = Vector([max(b[i] for b in bb) for i in range(3)])
        if all(lo[i] - 0.06 <= Hc[i] <= hi[i] + 0.06 for i in range(3)):
            vis_col = all(not c.hide_render for c in ob.users_collection)
            near.append((ob.name, [c.name for c in ob.users_collection][:2], vis_col, [s_.material.name if s_.material else None for s_ in ob.material_slots][:6]))
    info['near'] = near
    info['door_mats_after'] = [(s.material.name, getattr(s.material, 'surface_render_method', None), round(s.material.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value, 2) if s.material.node_tree and 'Principled BSDF' in s.material.node_tree.nodes else None) for s in o.material_slots]
if MODE == 'red':
    x = D.materials.new('RED'); x.use_nodes = True; p = x.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (1, 0, 0, 1); p.inputs['Emission Color'].default_value = (1, 0, 0, 1); p.inputs['Emission Strength'].default_value = 5
    gi = [s.material.name for s in o.material_slots].index('M_SightClear'); o.material_slots[gi].material = x
for c in D.collections:
    if c.name.startswith('INT_'): c.hide_render = True
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
if 'cyc' in MODE:
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = False
    try: sc.cycles.device = 'GPU'
    except Exception: pass
cd = D.cameras.new('PBC'); cam = D.objects.new('PBC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02
C = Vector((1.5313, 11.6061, 1.5211)); T = Vector((1.125, 11.5208, 1.5503))
cam.location = C; cam.rotation_euler = (T - C).to_track_quat('-Z', 'Y').to_euler(); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(42)
sc.render.resolution_x, sc.render.resolution_y = 320, 200; sc.render.resolution_percentage = 100; sc.render.filepath = OUT + '.png'
bpy.ops.render.render(write_still=True)
im = D.images.load(OUT + '.png'); px = im.pixels[:]
def at(u, v):
    i = ((199 - v) * 320 + u) * 4; return [round(c, 3) for c in px[i:i + 3]]
info['win_px'] = [at(110, 55), at(115, 40), at(100, 75)]; info['skin_px'] = at(250, 160)
json.dump(info, open(OUT + '.json', 'w'))
