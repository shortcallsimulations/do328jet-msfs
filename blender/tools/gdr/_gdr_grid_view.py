# GEAR_DOORS r1 checker renders on the REVIEW COPY (nothing saved): the doors' UV_TEX2 is made the active / render UV map (Workbench
# 'Texture' colour reads the active map, not the UV Map node) and the tex_slots2 slots get a colour-grid material.
#   blender -b gdr_review_r1.blend --python _gdr_grid_view.py -- <out dir>
import bpy, sys, os, math, json, traceback
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1:][0]; os.makedirs(OUT, exist_ok=True); D = bpy.data; R = {'renders': []}
try:
    DOORS = [o for o in D.objects if o.get('tex_slots2') is not None]
    img = D.images.new('GRID', 2048, 2048); img.generated_type = 'COLOR_GRID'
    mat = D.materials.new('GRID_TEST'); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes.get('Principled BSDF')
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; nt.links.new(tx.outputs['Color'], bs.inputs['Base Color'])
    for o in DOORS:
        o.data.uv_layers.active = o.data.uv_layers['UV_TEX2']; o.data.uv_layers['UV_TEX2'].active_render = True
        s2 = set(o['tex_slots2'])
        for ms in o.material_slots:
            if ms.material is not None and ms.material.name in s2: ms.material = mat
    R['doors'] = [o.name for o in DOORS]
    sc = bpy.context.scene; sc.frame_set(0); sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False; sc.render.resolution_x, sc.render.resolution_y = 900, 600; sc.render.resolution_percentage = 100; sc.display.render_aa = '8'
    cd = D.cameras.new('RC'); cam = D.objects.new('RC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.01
    V = {'mlg_lh_in': (['MLG_DoorLower_L', 'MLG_DoorMiddle_L'], (0.35, -0.6, -1.0), 40, False),
         'mlg_lh_side': (['MLG_DoorLower_L', 'MLG_DoorMiddle_L', 'MLG_DoorUpper_L'], (1.0, -0.3, -0.35), 44, False),
         'mlg_rh_in': (['MLG_DoorLower_R', 'MLG_DoorMiddle_R'], (-0.35, -0.6, -1.0), 40, False),
         'mlg_upper_lh': (['MLG_DoorUpper_L'], (0.6, -0.6, -1.0), 36, False),
         'nlg_front': (['NLG_FrontDoor_L', 'NLG_FrontDoor_R'], (0.25, -1.0, -0.6), 40, False),
         'nlg_rear': (['NLG_RearDoor_L', 'NLG_RearDoor_R'], (0.3, 1.0, -0.6), 40, False),
         'mlg_lower_solo': (['MLG_DoorLower_L'], (-0.9, -0.4, 0.3), 36, True),
         'mlg_middle_solo': (['MLG_DoorMiddle_L'], (-0.9, -0.4, 0.3), 36, True),
         'nlg_front_solo': (['NLG_FrontDoor_L'], (-0.9, -0.3, -0.3), 36, True),
         'nlg_rear_solo': (['NLG_RearDoor_L'], (-0.9, 0.3, -0.3), 36, True)}
    base = {o.name: o.hide_render for o in D.objects}
    for vn, (ON, dv, fov, solo) in V.items():
        for o in D.objects: o.hide_render = base[o.name]
        if solo:
            for o in D.objects:
                if o.type in ('MESH', 'CURVE') and o.name not in ON: o.hide_render = True
        pts = [D.objects[n].matrix_world @ Vector(c) for n in ON for c in D.objects[n].bound_box]
        mn = Vector([min(q[i] for q in pts) for i in range(3)]); mx = Vector([max(q[i] for q in pts) for i in range(3)])
        ctr = (mn + mx) * 0.5; rad = max((mx - mn).length * 0.5, 0.05); dist = rad * 1.2 / math.sin(math.radians(fov) * 0.5)
        C = ctr + Vector(dv).normalized() * dist; cam.location = C; cam.rotation_euler = (ctr - C).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
        sc.render.filepath = os.path.join(OUT, 'gdr_grid_%s.png' % vn); bpy.ops.render.render(write_still=True); R['renders'].append(vn)
    R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-2000:]
json.dump(R, open(os.path.join(OUT, '_grid_report.json'), 'w'), indent=1); print('GDR_GRID_DONE', R.get('ok'))
