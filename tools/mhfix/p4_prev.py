# EEVEE close-ups of the P4 lettering (BACKGROUND, read only, nothing saved): flip-step placard and FA panel, straight on + 30 deg.
#   blender -b <blend> --python p4_prev.py -- <out dir>
import bpy, sys, os, math, json, traceback
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'r': []}
try:
    sc.frame_set(0)
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try: sc.render.engine = eng; break
        except Exception: pass
    sc.render.resolution_x = sc.render.resolution_y = 1000; sc.render.film_transparent = False; sc.view_settings.view_transform = 'Standard'
    w = D.worlds.new('P4W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.6, 0.6, 0.6, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.2; sc.world = w
    sun = D.objects.new('P4S', D.lights.new('P4S', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 2.0
    cd = D.cameras.new('P4C'); cam = D.objects.new('P4C', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.002
    V = [('flipstep', ['DOOR_MainFlipStepUnder_L', 'DOOR_MainFlipStepUnder_L_Leg'], 'DOOR_MainFlipStepUnder_L'), ('fapanel', ['CAB_FA_Panel', 'CAB_FA_Panel_Leg'], 'CAB_FA_Panel')]
    keep = {o.name: o.hide_render for o in D.objects}
    for name, objs, ref in V:
        show = set(n for n in objs if n in D.objects)
        for o in D.objects:
            if o.type in ('MESH', 'CURVE'): o.hide_render = o.name not in show
        o = D.objects[ref]; n3 = o.matrix_world.to_3x3().inverted().transposed()
        P = [o.matrix_world @ Vector(c) for c in o.bound_box]; C = sum(P, Vector()) / 8; r = max((p - C).length for p in P)
        # the lettering side: normal of the largest face of the lettering-plate materials
        best = None
        for p in o.data.polygons:
            if best is None or p.area > best.area: best = p
        nrm = (n3 @ best.normal).normalized()
        if name == 'fapanel':
            lo = D.objects.get('CAB_FA_Panel_Leg')
            if lo and lo.data.polygons: nrm = (lo.matrix_world.to_3x3().inverted().transposed() @ lo.data.polygons[0].normal).normalized()
        if name == 'flipstep':
            lo = D.objects.get('DOOR_MainFlipStepUnder_L_Leg')
            if lo and lo.data.polygons: nrm = (lo.matrix_world.to_3x3().inverted().transposed() @ lo.data.polygons[0].normal).normalized()
            else:
                acc = Vector()
                for p in o.data.polygons:
                    if o.material_slots[p.material_index].material and o.material_slots[p.material_index].material.name in ('M_PlacardBlack', 'M_PlacardRed'): acc += (n3 @ p.normal) * p.area
                if acc.length > 0: nrm = acc.normalized()
        if name == 'fapanel' and D.objects.get('CAB_FA_Panel_Leg') is None:
            acc = Vector()
            for p in o.data.polygons:
                if o.material_slots[p.material_index].material and o.material_slots[p.material_index].material.name == 'M_FAPanelText': acc += (n3 @ p.normal) * p.area
            if acc.length > 0: nrm = acc.normalized()
        sun.rotation_euler = (-nrm).to_track_quat('-Z', 'Y').to_euler()
        for k, tilt in enumerate((0.0, 30.0)):
            side = nrm.cross(Vector((0, 0, 1))); side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
            d = (nrm * math.cos(math.radians(tilt)) + side * math.sin(math.radians(tilt))).normalized()
            cd.lens_unit = 'FOV'; cd.angle = math.radians(30); dist = r / math.sin(math.radians(15)) * 0.9
            cam.location = C + d * dist; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = os.path.join(OUT, 'p4_%s_%d.png' % (name, k)); bpy.ops.render.render(write_still=True); R['r'].append(sc.render.filepath)
    for o in D.objects:
        if o.name in keep: o.hide_render = keep[o.name]
    R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-2500:]
json.dump(R, open(os.path.join(OUT, 'p4_prev.json'), 'w'), indent=1); print('P4_PREV', R.get('ok'))
