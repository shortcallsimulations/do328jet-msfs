# DO328JET - exterior rebuild GO-LIVE PREVIEW (2026-10-16, the author: "Plan the go-live next"): the whole quad fuselage as it would be
# exported, built as review copies in the hidden collection LIVE_Prev - the model itself is not changed (FUS_Barrel / FUS_Aft /
# FUS_DorsalQuad / FUS_BellyQuad stay parked, FUS_Body / FUS_Dorsal / FUS_BellyFairing stay live).
#   LIVE_Fuselage   FUS_Barrel + FUS_Aft joined on the STA 16.43 ring (both end rims there dropped, the identical ring vertices welded)
#   LIVE_FuselageN  the same with today's surface normals on the outer skin (tools/ext/aft_surface_normals.py; Y_FROM limits it)
#   LIVE_BodyNose   what stays of FUS_Body: its QuadReplaced mask on with the vertex group extended aft (everything from STA 2.06 on is
#                   quad now) - evaluated copy
#   LIVE_Cur        today's FUS_Body + FUS_Dorsal + FUS_BellyFairing, evaluated and joined (wire comparison); wire twins *_Wire
# exec() with optional NORMALS_FROM (STA, default 16.43 = aft only; None = no custom normals), REMOVE=True.  Result in LIVE.
import bpy, bmesh, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = time.time(); COLL = 'LIVE_Prev'; SCR = r"C:\dev\do328jet\blender\tools\ext"
NORMALS_FROM = globals().get('NORMALS_FROM', 16.43)
Y_SEAM = 16.430
R = {'warn': []}

def kill_coll(name):
    c = bpy.data.collections.get(name)
    if c:
        for o in list(c.objects):
            me = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0: bpy.data.meshes.remove(me)
        bpy.data.collections.remove(c)

def stats(bm):
    nm = sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary); bd = sum(1 for e in bm.edges if e.is_boundary)
    vol = 0.0
    for f in bm.faces:
        vs = [v.co for v in f.verts]
        for k in range(1, len(vs)-1): vol += vs[0].dot(vs[k].cross(vs[k+1]))/6.0
    return dict(v=len(bm.verts), f=len(bm.faces), tris=sum(len(f.verts)-2 for f in bm.faces), non_manifold=nm, boundary=bd,
                closed=(nm == 0 and bd == 0), volume_m3=round(vol, 3))

def main():
    C = bpy.data.collections.new(COLL); bpy.context.scene.collection.children.link(C)
    dg = bpy.context.evaluated_depsgraph_get()
    # ---- joined quad fuselage
    bm = bmesh.new()
    for n in ('FUS_Barrel', 'FUS_Aft'):
        o = bpy.data.objects[n]; m = o.data.copy(); m.transform(o.matrix_world); bm.from_mesh(m); bpy.data.meshes.remove(m)
    pl = bm.faces.layers.int.get('fq_part')
    rims = [f for f in bm.faces if f[pl] == 3 and abs(f.calc_center_median().y-Y_SEAM) < 0.03]
    R['seam_rims_dropped'] = len(rims)
    bmesh.ops.delete(bm, geom=rims, context='FACES')
    near = [v for v in bm.verts if abs(v.co.y-Y_SEAM) < 0.03 and v.is_boundary]
    nb0 = len(near)
    res = bmesh.ops.remove_doubles(bm, verts=near, dist=1e-5)
    R['seam_welded'] = nb0-len([v for v in bm.verts if abs(v.co.y-Y_SEAM) < 0.03 and v.is_boundary])
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS'); R['loose_removed'] = len(loose)
    bm.normal_update()
    R['LIVE_Fuselage'] = stats(bm)
    me = bpy.data.meshes.new('LIVE_Fuselage'); bm.to_mesh(me); bm.free()
    for mat in bpy.data.objects['FUS_Barrel'].data.materials: me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new('LIVE_Fuselage', me); C.objects.link(ob)
    # ---- today's surface normals
    if NORMALS_FROM is not None:
        g = {'__name__': '__sn__', 'SRC': 'LIVE_Fuselage', 'DST': 'LIVE_FuselageN', 'COLL': COLL, 'Y_FROM': NORMALS_FROM,
             'REG': [(2.0, 4.9), (4.9, 16.43), (16.43, 22.3)]}
        exec(open(SCR+r"\aft_surface_normals.py", encoding='utf-8').read(), g); R['normals'] = g['result']
    # ---- what stays of FUS_Body
    fb = bpy.data.objects['FUS_Body']; mb = fb.data.copy(); mb.name = 'LIVE_BodyNose_src'
    vg = fb.vertex_groups['QUAD_Replaced']
    ob2 = fb.copy(); ob2.data = mb; ob2.name = 'LIVE_BodyNoseSrc'; C.objects.link(ob2)
    for c in list(ob2.users_collection):
        if c != C: c.objects.unlink(ob2)
    vg2 = ob2.vertex_groups['QUAD_Replaced']
    add = [v.index for v in mb.vertices if (fb.matrix_world @ v.co).y >= 2.06]
    vg2.add(add, 1.0, 'REPLACE')
    mk = ob2.modifiers['QuadReplaced']; mk.show_viewport = True; mk.show_render = True
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    mn = bpy.data.meshes.new_from_object(ob2.evaluated_get(dg)); mn.name = 'LIVE_BodyNose'
    on = bpy.data.objects.new('LIVE_BodyNose', mn); on.matrix_world = ob2.matrix_world; C.objects.link(on)
    b2 = bmesh.new(); b2.from_mesh(mn); b2.transform(on.matrix_world)
    R['LIVE_BodyNose'] = stats(b2); R['LIVE_BodyNose']['y'] = [round(min(v.co.y for v in b2.verts), 3), round(max(v.co.y for v in b2.verts), 3)]; b2.free()
    bpy.data.objects.remove(ob2, do_unlink=True); bpy.data.meshes.remove(mb)
    # ---- today (evaluated, joined) for the wire comparison + per-object stats
    bc = bmesh.new()
    for n in ('FUS_Body', 'FUS_Dorsal', 'FUS_BellyFairing'):
        o = bpy.data.objects[n]; m = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); m.transform(o.matrix_world)
        b3 = bmesh.new(); b3.from_mesh(m); R.setdefault('now', {})[n] = stats(b3); b3.free()
        bc.from_mesh(m); bpy.data.meshes.remove(m)
    mc = bpy.data.meshes.new('LIVE_Cur'); bc.to_mesh(mc); bc.free()
    for mat in bpy.data.objects['FUS_Body'].data.materials: mc.materials.append(mat)
    oc = bpy.data.objects.new('LIVE_Cur', mc); C.objects.link(oc)
    for n in ('FUS_DorsalQuad', 'FUS_BellyQuad'):
        o = bpy.data.objects[n]; b3 = bmesh.new(); b3.from_mesh(o.data); b3.transform(o.matrix_world); R.setdefault('live', {})[n] = stats(b3); b3.free()
    R['live']['LIVE_Fuselage'] = R['LIVE_Fuselage']; R['live']['LIVE_BodyNose'] = R['LIVE_BodyNose']
    R['tris_now'] = sum(v['tris'] for v in R['now'].values()); R['tris_live'] = sum(v['tris'] for v in R['live'].values())
    # ---- wire twins
    mw = bpy.data.materials.get('M_TrialWire') or bpy.data.materials.new('M_TrialWire'); mw.diffuse_color = (0.02, 0.02, 0.025, 1)
    for src in ('LIVE_Fuselage', 'LIVE_Cur', 'FUS_DorsalQuad', 'FUS_BellyQuad'):
        s = bpy.data.objects[src]; w = bpy.data.objects.new(src.replace('FUS_', 'LIVE_')+'_Wire', s.data.copy()); w.matrix_world = s.matrix_world
        C.objects.link(w); w.data.materials.clear(); w.data.materials.append(mw)
        wm = w.modifiers.new('W', 'WIREFRAME'); wm.thickness = 0.004; wm.use_replace = True; wm.offset = 1.0
    C.hide_render = True
    lc = bpy.context.view_layer.layer_collection.children.get(COLL)
    if lc: lc.hide_viewport = True
    bpy.context.view_layer.update()
    R['t'] = round(time.time()-T0, 1)
    return R

kill_coll(COLL)
if globals().get('REMOVE'):
    result = {'removed': True}
else:
    try:
        result = main()
    except Exception:
        import traceback; R['error'] = traceback.format_exc()[-1800:]; result = R
LIVE = result
