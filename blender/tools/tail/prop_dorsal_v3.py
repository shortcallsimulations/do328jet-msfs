# DO328JET - dorsal fin v3 PROPOSAL driver (2026-10-14, review only - nothing saved).
# Builds PROP_DorsalFin (+ v3b: PROP_Fin / PROP_FinBoot cut under the fillet) from dorsal_v3_geom.py next to the untouched originals, renders "now" / "prop"
# from the two solved photo cameras (tex/_rend_cams_tail.json) and three review views, then hides the PROP objects again.
# Foreground: exec() -> geometry now, renders in a timer; result json in OUT/_prop_v3.json.
import bpy, bmesh, math, json, os
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet_model\scripts"
TOOLS = r"C:\dev\do328jet\blender\tools\tail"
OUT = globals().get('OUT_DIR', r"C:\dev\do328jet\blender\tex\tail\v3")
RENDER = globals().get('RENDER', True)
os.makedirs(OUT, exist_ok=True)
NS = {}; exec(open(SCR+r"\tail_geom.py", encoding="utf-8").read(), NS); NS['TG'] = NS
exec(open(SCR+r"\emp_mesh.py", encoding="utf-8").read(), NS)
exec(open(TOOLS+r"\dorsal_v3_geom.py", encoding="utf-8").read(), NS)
info = {'kink3': NS['KINK3']}
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
def make(name, V, F, like, mats, sharp=35):
    kill(name)
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
    for m in mats: me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    for c in like.users_collection: c.objects.link(ob)
    ob["detail"] = "PROPOSAL dorsal v3 (2026-10-14) - review only"
    return ob
src = bpy.data.objects["EMP_DorsalFin"]; boot = bpy.data.objects["EMP_DeiceBoot_Fin"]
V, F = NS['dorsal_fin3']()
P = make("PROP_DorsalFin", V, F, src, list(src.data.materials))
for m in src.modifiers:                                   # BagTrim (baggage-compartment lining cutter)
    if m.type == 'BOOLEAN':
        n = P.modifiers.new(m.name, 'BOOLEAN'); n.operation = m.operation; n.object = m.object; n.solver = m.solver
# v3b: the dorsal ends ON the fin skin; the fin and its LE boot are cut away underneath it (box STA <= DF3_YE, WL <= corner), so the
# fillet runs into the fin as one smooth skin.  Review copies only - EMP_Fin / EMP_DeiceBoot_Fin are not touched.  No chamfer boot
# (the author 2026-10-14 + TMJ Ice & Rain Fig. 13 + 5 of 7 JET photos: the lower fin boot starts at the corner).
kill("PROP_ChamferBoot")
FC = NS['FIN_CUT3']
kill("PROP_FinCut"); cme = bpy.data.meshes.new("PROP_FinCut")
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(cme); bm.free()
CUT = bpy.data.objects.new("PROP_FinCut", cme); src.users_collection[0].objects.link(CUT)
CUT.location = (0.0, 0.5*(FC['y0']+FC['y1']), 0.5*(FC['z0']+FC['z1'])); CUT.scale = (2*FC['x'], FC['y1']-FC['y0'], FC['z1']-FC['z0'])
CUT.display_type = 'BOUNDS'; CUT.hide_render = True
dg = bpy.context.evaluated_depsgraph_get()
def cut_copy(name, ob):
    kill(name)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); me.name = name
    o = bpy.data.objects.new(name, me); o.matrix_world = ob.matrix_world.copy()
    for c in ob.users_collection: c.objects.link(o)
    m = o.modifiers.new("FinCut3", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = CUT; m.solver = 'EXACT'
    o["detail"] = "PROPOSAL dorsal v3b - %s cut under the new fillet (review only)" % ob.name
    return o
FIN = bpy.data.objects["EMP_Fin"]
PF = cut_copy("PROP_Fin", FIN); PB = cut_copy("PROP_FinBoot", boot)
info['verts'] = {'PROP_DorsalFin': len(P.data.vertices), 'PROP_Fin': len(PF.data.vertices), 'PROP_FinBoot': len(PB.data.vertices)}
PROPS = [P, PF, PB]
HIDE_IN_PROP = [src, FIN, boot]
def look(pos, tgt):
    pos = Vector(pos); d = Vector(tgt)-pos; q = d.to_track_quat('-Z', 'Y')
    return [list(r) for r in (Matrix.Translation(pos) @ q.to_matrix().to_4x4())]
CAMS = json.load(open(r"C:\dev\do328jet\blender\tex\_rend_cams_tail.json"))
CAMS += [dict(name='q_aftL', M=look((6.2, 25.8, 8.2), (0.0, 18.0, 4.7)), fov=30.0, res=[1600, 1000]),
         dict(name='q_fwdL', M=look((7.5, 10.5, 7.2), (0.0, 17.4, 4.6)), fov=30.0, res=[1600, 1000]),
         dict(name='side_L', M=look((32.0, 17.3, 4.9), (0.0, 17.3, 4.9)), fov=15.0, res=[1800, 900]),
         dict(name='q_top', M=look((5.0, 14.5, 9.5), (0.0, 18.0, 4.4)), fov=34.0, res=[1600, 1000])]
def _vis(state):
    now = state == 'now'
    for o in HIDE_IN_PROP: o.hide_render = not now
    for o in PROPS: o.hide_render = now
STATES = globals().get('STATES', ('now', 'prop'))
def _run():
    out = dict(info, done=[], file=bpy.data.filepath); sc = bpy.context.scene
    out['engine'] = sc.render.engine; out['film_transparent'] = sc.render.film_transparent
    keep = dict(cam=sc.camera, rx=sc.render.resolution_x, ry=sc.render.resolution_y, rp=sc.render.resolution_percentage,
                fp=sc.render.filepath, srh=[o.hide_render for o in HIDE_IN_PROP], ft=sc.render.film_transparent)
    cd = bpy.data.cameras.new('_rendCam'); cam = bpy.data.objects.new('_rendCam', cd); sc.collection.objects.link(cam)
    try:
        cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.02; cd.clip_end = 400; sc.camera = cam; sc.render.resolution_percentage = 100
        for state in STATES:
            _vis(state)
            for c in CAMS:
                cam.matrix_world = Matrix(c['M']); cd.angle = math.radians(c['fov']); sc.render.resolution_x, sc.render.resolution_y = c['res']
                cd.shift_x, cd.shift_y = c.get('shift', (0.0, 0.0))
                sc.render.film_transparent = c['name'] in ('bada_side', 'ljr_side')   # alpha = silhouette mask for the photo overlays
                sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (c['name'], state)); bpy.ops.render.render(write_still=True)
                out['done'].append('%s_%s' % (c['name'], state))
    except Exception:
        import traceback; out['err'] = traceback.format_exc()[-2000:]
    finally:
        sc.camera = keep['cam']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.resolution_percentage = keep['rp']; sc.render.filepath = keep['fp']; 
        for o, h in zip(HIDE_IN_PROP, keep['srh']): o.hide_render = h
        sc.render.film_transparent = keep['ft']
        for o in PROPS: o.hide_render = True; o.hide_set(True)
        bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(cd)
        json.dump(out, open(os.path.join(OUT, '_prop_v3.json'), 'w'), indent=1)
    return None
if RENDER:
    bpy.app.timers.register(_run, first_interval=0.3)
else:
    for o in PROPS: o.hide_render = True; o.hide_set(True)
CUT.hide_set(True)
result = dict(info, queued=len(CAMS)*len(STATES) if RENDER else 0)
