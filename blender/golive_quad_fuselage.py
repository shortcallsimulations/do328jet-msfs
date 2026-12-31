# DO328JET - exterior rebuild GO-LIVE (v0.75, 2026-10-16; the author on the go-live preview sheets: "Ok to go live! Keep the darker seam").
# Pipeline step after the quad builders (build_fusquad.py NOSE/INSTALL, build_fusquad_aft.py INSTALL, build_quad_dorsal.py INSTALL,
# build_quad_belly.py INSTALL).  Re-runnable: rebuilds FUS_Fuselage from the parked FUS_Barrel + FUS_Aft and sets what renders.
#   FUS_Fuselage   FUS_Barrel + FUS_Aft joined on the STA 16.43 ring (the two end rims there dropped, the identical ring vertices
#                  welded) -> one closed 20 mm shell STA 2.052 - tip; today's surface normals on the aft part (STA >= 16.43) as
#                  custom split normals (tools/ext/aft_surface_normals.py; not on the nose / barrel: no gain / worse there)
#   LIVE (render): FUS_Fuselage, FUS_DorsalQuad, FUS_BellyQuad
#   OFF (kept in the file, hidden): FUS_Body (source surface of the quad builders and the detail scripts), FUS_Dorsal and
#                  FUS_BellyFairing (source lofts of the fairing builders), FUS_Barrel / FUS_Aft (builder outputs, joined here)
# The radome joint keeps its 4 mm gap (radome 2.048 / skin 2.052): it now shows the skin's forward-facing front rim - a darker seam
# line than v0.74 (the author: keep).  exec() with optional REVERT=True (back to the v0.74 set: FUS_Body + old fairings live).
import bpy, bmesh, time
SCR = r"C:\dev\do328jet\blender\tools\ext"
TAG = "fuselage_quad_live_v1"; NAME = "FUS_Fuselage"; Y_SEAM = 16.430; NORMALS_FROM = 16.43
LIVE = [NAME, 'FUS_DorsalQuad', 'FUS_BellyQuad']; OFF = ['FUS_Body', 'FUS_Dorsal', 'FUS_BellyFairing', 'FUS_Barrel', 'FUS_Aft']
R = {}

def stats(bm):
    nm = sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary); bd = sum(1 for e in bm.edges if e.is_boundary)
    return dict(v=len(bm.verts), f=len(bm.faces), tris=sum(len(f.verts)-2 for f in bm.faces), non_manifold=nm, boundary=bd)

def show(names, on):
    for n in names:
        o = bpy.data.objects.get(n)
        if not o: R.setdefault('missing', []).append(n); continue
        o.hide_render = not on
        try: o.hide_set(not on)
        except Exception: pass

def main():
    if globals().get('REVERT'):
        show(LIVE, False); show(['FUS_Body', 'FUS_Dorsal', 'FUS_BellyFairing'], True); R['reverted'] = True; return R
    bm = bmesh.new()
    for n in ('FUS_Barrel', 'FUS_Aft'):
        o = bpy.data.objects[n]; m = o.data.copy(); m.transform(o.matrix_world); bm.from_mesh(m); bpy.data.meshes.remove(m)
    pl = bm.faces.layers.int.get('fq_part')
    rims = [f for f in bm.faces if f[pl] == 3 and abs(f.calc_center_median().y-Y_SEAM) < 0.03]
    bmesh.ops.delete(bm, geom=rims, context='FACES')
    near = [v for v in bm.verts if abs(v.co.y-Y_SEAM) < 0.03 and v.is_boundary]; n0 = len(near)
    bmesh.ops.remove_doubles(bm, verts=near, dist=1e-5)
    R.update(seam_rims_dropped=len(rims), seam_welded=n0-len([v for v in bm.verts if abs(v.co.y-Y_SEAM) < 0.03 and v.is_boundary]))
    bm.normal_update(); R['mesh'] = stats(bm)
    if R['mesh']['non_manifold'] or R['mesh']['boundary'] or R['seam_rims_dropped'] != 292:
        bm.free(); raise RuntimeError('join check failed: %s' % R)
    me = bpy.data.meshes.new(NAME+'_tmp'); bm.to_mesh(me); bm.free()
    for mat in bpy.data.objects['FUS_Barrel'].data.materials: me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    tmp = bpy.data.objects.new('_FUSF_src', me); bpy.data.collections['EXT_Fuselage'].objects.link(tmp)
    g = {'__name__': '__sn__', 'SRC': '_FUSF_src', 'DST': '_FUSF_n', 'COLL': 'EXT_Fuselage', 'Y_FROM': NORMALS_FROM,
         'REG': [(2.0, 4.9), (4.9, 16.43), (16.43, 22.3)]}
    exec(open(SCR+r"\aft_surface_normals.py", encoding='utf-8').read(), g); R['normals'] = g['result']
    src_n = bpy.data.objects['_FUSF_n']; mesh = src_n.data
    bpy.data.objects.remove(src_n, do_unlink=True); bpy.data.objects.remove(tmp, do_unlink=True); bpy.data.meshes.remove(me)
    ob = bpy.data.objects.get(NAME)
    if ob:
        old = ob.data; ob.data = mesh
        if old.users == 0: bpy.data.meshes.remove(old)
    else:
        ob = bpy.data.objects.new(NAME, mesh); bpy.data.collections['EXT_Fuselage'].objects.link(ob)
    mesh.name = NAME
    for c in list(ob.users_collection):
        if c.name != 'EXT_Fuselage': c.objects.unlink(ob)
    ob['tag'] = TAG
    ob['detail'] = ("Fuselage skin STA 2.052 - tip as one clean quad shell (exterior rebuild steps 1-3 live): FUS_Barrel (nose + barrel, "
                    "%s) + FUS_Aft (%s) joined on the STA 16.43 ring, 20 mm skin, today's surface normals on the aft part"
                    % (bpy.data.objects['FUS_Barrel'].get('tag'), bpy.data.objects['FUS_Aft'].get('tag')))
    ob['status'] = "live from v0.75 (the author 2026-10-16: 'Ok to go live! Keep the darker seam'); rebuilt by golive_quad_fuselage.py"
    show(OFF, False); show(LIVE, True)
    R['live'] = {n: dict(hide_render=bpy.data.objects[n].hide_render) for n in LIVE}
    R['off'] = {n: dict(hide_render=bpy.data.objects[n].hide_render) for n in OFF if n in bpy.data.objects}
    return R

try:
    result = main()
except Exception:
    import traceback; R['error'] = traceback.format_exc()[-1500:]; result = R
GOLIVE = result
