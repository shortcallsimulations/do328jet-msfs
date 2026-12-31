# P3 / P4 survey renders (BACKGROUND, read only, nothing saved): each listed object alone (+ optional context), framed from a direction,
# Workbench material colours + cavity, plus a wireframe-overlay twin (edges dark) so the triangle density shows.
#   blender -b <blend> --python p34_survey.py -- <views.json> <out dir>
# view: {name, objs: [names], ctx: [names], dir: [x,y,z], fov, fill (0..1 of the frame), center (opt), radius (opt)}
import bpy, sys, os, json, math, time, traceback
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; VJ, OUT = a[:2]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'t0': time.strftime('%H:%M:%S'), 'renders': []}
try:
    sc.frame_set(0)
    cd = D.cameras.new('SVC'); cam = D.objects.new('SVC', cd); sc.collection.objects.link(cam); sc.camera = cam
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.film_transparent = False; sc.render.resolution_x = sc.render.resolution_y = 900
    sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.show_specular_highlight = True; sh.background_type = 'VIEWPORT'; sh.background_color = (0.9, 0.9, 0.88)
    sc.display.render_aa = '8'
    V = json.load(open(VJ)); keep0 = {o.name: o.hide_render for o in D.objects}
    for v in V:
        t1 = time.time(); objs = [D.objects[n] for n in v['objs'] if n in D.objects]; ctx = [D.objects[n] for n in v.get('ctx', []) if n in D.objects]
        show = set(o.name for o in objs + ctx)
        for o in D.objects: o.hide_render = (o.name not in show) if o.type in ('MESH', 'CURVE') else o.hide_render
        P = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
        lo = Vector((min(p.x for p in P), min(p.y for p in P), min(p.z for p in P))); hi = Vector((max(p.x for p in P), max(p.y for p in P), max(p.z for p in P)))
        C = Vector(v['center']) if 'center' in v else (lo + hi) / 2; r = v.get('radius', (hi - lo).length / 2 * v.get('fill', 1.0))
        if v['dir'] == 'auto':                      # area-weighted mean face normal of the targets (flat placards / dials)
            acc = Vector()
            for o in objs:
                if o.type != 'MESH': continue
                n3 = o.matrix_world.to_3x3().inverted().transposed()
                for p in o.data.polygons: acc += (n3 @ p.normal).normalized() * p.area
            d = acc.normalized() if acc.length > 1e-9 else Vector((1, 0, 0))
        else:
            d = Vector(v['dir']).normalized()
        fov = math.radians(v.get('fov', 30)); dist = r / math.sin(fov / 2) * 1.05
        cd.lens_unit = 'FOV'; cd.angle = fov; cd.clip_start = max(0.001, dist - 3 * r); cd.clip_end = dist + 3 * r
        cam.location = C + d * dist; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        sh.show_object_outline = False; sc.display.shading.color_type = 'MATERIAL'
        sc.render.filepath = os.path.join(OUT, v['name'] + '.png'); bpy.ops.render.render(write_still=True)
        # wire twin: Workbench can't draw wires in render; use a wireframe modifier copy instead
        wires = []
        for o in objs:
            if o.type != 'MESH': continue
            m = o.modifiers.new('SVW', 'WIREFRAME'); m.thickness = max(r * 0.0015, 0.00005); m.use_replace = False; m.use_even_offset = True
            m.material_offset = len(o.material_slots); wires.append((o, m))
            mw_ = D.materials.get('SVW_Wire') or D.materials.new('SVW_Wire'); mw_.diffuse_color = (0.05, 0.05, 0.08, 1); o.data.materials.append(mw_)
        sc.render.filepath = os.path.join(OUT, v['name'] + '_wire.png'); bpy.ops.render.render(write_still=True)
        for o, m in wires: o.modifiers.remove(m); o.data.materials.pop()
        tri = 0
        for o in objs:
            if o.type == 'MESH': tri += sum(len(p.vertices) - 2 for p in o.data.polygons)
        R['renders'].append([v['name'], tri, round(time.time() - t1, 1)])
    for o in D.objects:
        if o.name in keep0: o.hide_render = keep0[o.name]
    R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S'); json.dump(R, open(os.path.join(OUT, 'survey_rep.json'), 'w'), indent=1); print('P34_SURVEY', R.get('ok'))
