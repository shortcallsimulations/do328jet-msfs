# DO328JET - v0.66 nose-shape preview (render only): today's fair nose surface vs the candidate with the side-window panel flattened to the
# photo-measured bottom edge.  Builds both skins (no openings, glazing outlines as thin dark tubes) in a temporary collection, renders each
# from CAMS (Workbench studio, smooth), then deletes everything it made.  exec() from a timer: DATA (json), CAMS, OUT_DIR.
import bpy, json, math, os
from mathutils import Vector, Matrix
D = json.load(open(globals()['DATA'])); CAMS = globals()['CAMS']; OUT = globals()['OUT_DIR']; os.makedirs(OUT, exist_ok=True)
RES = os.path.join(OUT, '_prev.json')
def _run():
    out = {'done': []}; sc = bpy.context.scene; made = []
    col = bpy.data.collections.new('_PREV_Nose'); sc.collection.children.link(col)
    keep = dict(cam=sc.camera, eng=sc.render.engine, rx=sc.render.resolution_x, ry=sc.render.resolution_y, fp=sc.render.filepath)
    sh = sc.display.shading; ks = dict(light=sh.light, ct=sh.color_type, cav=sh.show_cavity, spec=sh.show_specular_highlight)
    vis = {o.name: o.hide_render for o in bpy.data.objects}
    mw = bpy.data.materials.new('_prev_skin'); mw.diffuse_color = (0.86, 0.87, 0.89, 1); mw.roughness = 0.35
    md = bpy.data.materials.new('_prev_line'); md.diffuse_color = (0.05, 0.05, 0.06, 1)
    try:
        objs = {}
        for nm in ('now', 'new'):
            me = bpy.data.meshes.new('_prev_'+nm); me.from_pydata(D[nm]['V'], [], D[nm]['F']); me.update(); me.shade_smooth(); me.materials.append(mw)
            o = bpy.data.objects.new('_prev_'+nm, me); col.objects.link(o); made.append(o); objs[nm] = [o]
            for k, L in enumerate(D[nm]['lines']):
                cu = bpy.data.curves.new('_prevl_%s_%d' % (nm, k), 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.004; cu.bevel_resolution = 2
                sp = cu.splines.new('POLY'); sp.points.add(len(L)); sp.use_cyclic_u = True
                for i, p in enumerate(L+[L[0]]): sp.points[i].co = (p[0], p[1], p[2], 1)
                cu.materials.append(md); oc = bpy.data.objects.new(cu.name, cu); col.objects.link(oc); made.append(oc); objs[nm].append(oc)
        cd = bpy.data.cameras.new('_prevCam'); cam = bpy.data.objects.new('_prevCam', cd); sc.collection.objects.link(cam); made.append(cam)
        cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.05; sc.camera = cam; sc.render.engine = 'BLENDER_WORKBENCH'
        sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = False; sh.show_specular_highlight = True
        for nm_c, M, fov, res in CAMS:
            cam.matrix_world = Matrix(M); cd.angle = math.radians(fov); sc.render.resolution_x, sc.render.resolution_y = res
            for nm in ('now', 'new'):
                show = set(o.name for o in objs[nm])
                for o in bpy.data.objects:
                    if o.type in ('MESH', 'CURVE', 'FONT'): o.hide_render = o.name not in show
                sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (nm_c, nm)); bpy.ops.render.render(write_still=True); out['done'].append('%s_%s' % (nm_c, nm))
    except Exception:
        import traceback; out['err'] = traceback.format_exc()[-2000:]
    finally:
        for n, h in vis.items():
            o = bpy.data.objects.get(n)
            if o: o.hide_render = h
        for o in made:
            d_ = o.data; bpy.data.objects.remove(o, do_unlink=True)
            try:
                if d_ and d_.users == 0:
                    (bpy.data.meshes if isinstance(d_, bpy.types.Mesh) else bpy.data.curves if isinstance(d_, bpy.types.Curve) else bpy.data.cameras).remove(d_)
            except Exception: pass
        bpy.data.collections.remove(col)
        for m in (mw, md): bpy.data.materials.remove(m)
        sc.camera = keep['cam']; sc.render.engine = keep['eng']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']; sc.render.filepath = keep['fp']
        sh.light = ks['light']; sh.color_type = ks['ct']; sh.show_cavity = ks['cav']; sh.show_specular_highlight = ks['spec']
        json.dump(out, open(RES, 'w'))
    return None
bpy.app.timers.register(_run, first_interval=0.3)
result = {'queued': len(CAMS)}
