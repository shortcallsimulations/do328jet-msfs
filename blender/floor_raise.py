# DO328JET - cockpit floor LEVELS (v0.63, 2026-10-13; was v0.60 'floor raised to one height').  Airframe step, idempotent (each touched
# object carries ['floor_dz'] = its offset from the original floor WL 2.040); MODE='undo' puts everything back to WL 2.040.
# Run before build_pedals.py (which builds on the forward level FL 2.115).
# v0.63 (the author's cabin-door GoPro photo, fisheye camera solve - reference only; the author picked 'Two levels'): the floor at the pedals
#   (front photos: pads WL 2.19-2.37 ~35 mm over their floor channels) and over the nose-gear bay (roof WL 2.09-2.10, aft wall STA
#   3.793) stays at WL 2.115, but aft of the bay the door photo puts it at ~WL 2.00 (the pedestal's aft face ~0.33 m tall, the seat
#   cushions ~0.45 m over it, one ~0.2 m step down to the entrance passage).  -> FORWARD level 2.115 up to STA_S 3.805 (5 mm aft of the
#   NLG hump's aft face), AFT level 2.000 from there to the entrance riser (STA 4.12) and on the side platforms beside the passage.
#   CKPT_Floor is cut at STA_S: its aft part becomes CKPT_FloorAft (lowered, with a carpeted 115 mm riser at STA_S; the full original
#   mesh is kept as the fake-user mesh 'CKPT_Floor_full' for re-runs / undo).  Seat tracks, floor side platforms, the entrance risers'
#   top and the seat bases go to the aft level; column boots stay on the forward one.  Floor-standing parts whose bottoms sat at the
#   original WL 2.040 (pedestal, side consoles + trims, stowage units, racks, columns, wing lowers, lining ...) are extended down to
#   FL_A - 0.010 (originals in ['floor_ext'] for undo); under the forward level they stay hidden.
# v0.60: floor raised to WL 2.115 over the nose-gear well (the author: 'the cockpit floor is one height'; v0.53's CKPT_NLGHump top 2.11).
# Writes _floor_raise.json.
import bpy, bmesh, json
from mathutils import Vector, Matrix
OUT = r"C:\dev\do328jet\blender\_floor_raise.json"
FL0 = 2.040
FL_F, FL_A = 2.115, float(globals().get('FL_AFT', 2.000))
DZ_F, DZ_A = FL_F-FL0, FL_A-FL0
STA_S = float(globals().get('STA_STEP', 3.805))
FL1, DZ = FL_F, DZ_F                                      # legacy names (forward level)
MOVE = {'CKPT_ColumnBoot_L': DZ_F, 'CKPT_ColumnBoot_R': DZ_F,
        'CKPT_FloorSide_L': DZ_A, 'CKPT_FloorSide_R': DZ_A, 'CKPT_SeatTracks_L': DZ_A, 'CKPT_SeatTracks_R': DZ_A}
RISE_TOP = {'CKPT_WalkwayRisers': DZ_A}                   # vertices at the cockpit-floor level follow it
SEAT = {'CKPT_Seat_L': DZ_A, 'CKPT_Seat_R': DZ_A}         # base [2.06, SEAT_SPLIT] mapped to [2.06 + dz, SEAT_SPLIT]
SEAT_LO, SEAT_SPLIT = 2.060, 2.200
EXT_BAND = (2.034, 2.048)                                 # original floor-level bottoms
def seat_map(z, dz, inv=False):
    a0, a1 = SEAT_LO, SEAT_LO+dz
    if z >= SEAT_SPLIT: return z
    if inv: return SEAT_SPLIT-(SEAT_SPLIT-z)*(SEAT_SPLIT-a0)/(SEAT_SPLIT-a1)
    return SEAT_SPLIT-(SEAT_SPLIT-z)*(SEAT_SPLIT-a1)/(SEAT_SPLIT-a0)
def skin_tree():
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); fo = bpy.data.objects['FUS_Body'].evaluated_get(dg); fm = fo.to_mesh()
    T = BVHTree.FromPolygons([fo.matrix_world @ v.co for v in fm.vertices], [tuple(q.vertices) for q in fm.polygons]); fo.to_mesh_clear()
    return T
def clamp(o, SK, store=None):
    """pull floor vertices that are not 10 mm inside the skin's inner surface back inboard (ray from the centreline outboard)"""
    M = o.matrix_world; Mi = M.inverted(); cl = []
    for v in o.data.vertices:
        p = M @ v.co
        if abs(p.x) < 0.2: continue
        sg = 1.0 if p.x > 0 else -1.0; h = SK.ray_cast(Vector((0.0, p.y, p.z)), Vector((sg, 0.0, 0.0)), 2.0)
        if h[0] is not None and abs(p.x) > abs(h[0].x)-0.010:
            cl.append([v.index, p.x]); v.co = Mi @ Vector((sg*(abs(h[0].x)-0.010), p.y, p.z))
    o.data.update(); return cl
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
def run(undo=False):
    R = {'mode': 'undo' if undo else 'apply', 'fl_fwd': FL0 if undo else FL_F, 'fl_aft': FL0 if undo else FL_A, 'sta_step': STA_S,
         'moved': [], 'rise': {}, 'seat': {}, 'ext': {}, 'skipped': []}
    for n, dz in MOVE.items():
        o = bpy.data.objects.get(n)
        if o is None: continue
        cur = float(o.get('floor_dz', 0.0)); tgt = 0.0 if undo else dz; d = tgt-cur
        if abs(d) < 1e-9: R['skipped'].append(n); continue
        o.matrix_world = Matrix.Translation((0.0, 0.0, d)) @ o.matrix_world; o['floor_dz'] = tgt; R['moved'].append([n, round(d, 4)])
    for n, dz in RISE_TOP.items():
        o = bpy.data.objects.get(n)
        if o is None: continue
        cur = float(o.get('floor_dz', 0.0)); tgt = 0.0 if undo else dz; d = tgt-cur
        if abs(d) < 1e-9: R['skipped'].append(n); continue
        M = o.matrix_world; Mi = M.inverted(); thr = (FL0+cur)-0.01; k = 0
        for v in o.data.vertices:
            p = M @ v.co
            if p.z >= thr: v.co = Mi @ Vector((p.x, p.y, p.z+d)); k += 1
        o.data.update(); o['floor_dz'] = tgt; R['rise'][n] = k
    for n, dz in SEAT.items():
        o = bpy.data.objects.get(n)
        if o is None: continue
        cur = float(o.get('floor_dz', 0.0)); tgt = 0.0 if undo else dz
        if abs(tgt-cur) < 1e-9: R['skipped'].append(n); continue
        M = o.matrix_world; Mi = M.inverted(); k = 0
        for v in o.data.vertices:
            p = M @ v.co
            z0 = seat_map(p.z, cur, inv=True) if abs(cur) > 1e-9 else p.z     # back to the original base
            z2 = seat_map(z0, tgt) if abs(tgt) > 1e-9 else z0
            if abs(z2-p.z) > 1e-9: v.co = Mi @ Vector((p.x, p.y, z2)); k += 1
        o.data.update(); o['floor_dz'] = tgt; R['seat'][n] = k
    # ---- CKPT_Floor: forward level (object offset DZ_F) + CKPT_FloorAft (aft level) cut at STA_S
    o = bpy.data.objects.get('CKPT_Floor')
    if o is not None:
        full = bpy.data.meshes.get('CKPT_Floor_full')
        if full is None:                                   # first run: keep the uncut mesh (clamp undone) as the master
            M = o.matrix_world; Mi = M.inverted()
            for i, x in o.get('floor_clamp', []):
                p = M @ o.data.vertices[int(i)].co; o.data.vertices[int(i)].co = Mi @ Vector((x, p.y, p.z))
            if 'floor_clamp' in o: del o['floor_clamp']
            full = o.data.copy(); full.name = 'CKPT_Floor_full'; full.use_fake_user = True
        kill('CKPT_FloorAft')
        cur = float(o.get('floor_dz', 0.0)); tgt = 0.0 if undo else DZ_F
        if abs(tgt-cur) > 1e-9: o.matrix_world = Matrix.Translation((0.0, 0.0, tgt-cur)) @ o.matrix_world
        o['floor_dz'] = tgt
        old = o.data; o.data = full.copy(); o.data.name = 'CKPT_Floor'
        if old.users == 0: bpy.data.meshes.remove(old)
        if 'floor_clamp' in o: del o['floor_clamp']
        if not undo:
            SK = skin_tree()
            Mi = o.matrix_world.inverted(); pc = Mi @ Vector((0.0, STA_S, FL_F)); pn = (Mi.to_3x3().transposed() @ Vector((0.0, 1.0, 0.0))).normalized()
            # forward part
            bm = bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=pc, plane_no=pn, clear_outer=True)
            bm.to_mesh(o.data); bm.free(); o.data.update()
            o['floor_clamp'] = clamp(o, SK)
            # aft part, one level lower, with the riser up to the forward level
            ma = full.copy(); ma.name = 'CKPT_FloorAft'
            bm = bmesh.new(); bm.from_mesh(ma)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=pc, plane_no=pn, clear_inner=True)
            dzl = DZ_A-DZ_F
            top_l = max(v.co.z for v in bm.verts)
            cut = sorted([v for v in bm.verts if abs(v.co.y-pc.y) < 1e-4 and abs(v.co.z-top_l) < 1e-4], key=lambda v: v.co.x)
            up = [bm.verts.new((v.co.x, v.co.y, v.co.z-dzl)) for v in cut]                  # riser top (forward level, local coords)
            bm.faces.ensure_lookup_table(); mat_i = bm.faces[0].material_index if len(bm.faces) else 0
            for a, b, c, d in zip(cut[:-1], cut[1:], up[1:], up[:-1]):
                f = bm.faces.new((a, b, c, d)); f.material_index = mat_i
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            bm.to_mesh(ma); bm.free(); ma.update()
            a_ = bpy.data.objects.new('CKPT_FloorAft', ma)
            for c in o.users_collection: c.objects.link(a_)
            a_.matrix_world = Matrix.Translation((0.0, 0.0, dzl)) @ o.matrix_world; a_['floor_dz'] = DZ_A
            a_["detail"] = ("Cockpit floor AFT level WL %.3f from STA %.3f (aft wall of the nose-gear bay) to the entrance riser, with a %d mm "
                            "carpeted riser up to the forward level WL %.3f - the author's cabin-door photo (v0.63, 'Two levels'), height from its "
                            "camera solve ~WL 2.00" % (FL_A, STA_S, round(-dzl*1000), FL_F))
            R['floor_clamped'] = len(o['floor_clamp']); R['aft_clamped'] = len(clamp(a_, SK)); R['riser_quads'] = max(0, len(cut)-1)
    # ---- floor-standing bottoms at the original WL 2.040 -> just under the aft level (originals kept for undo)
    ck = bpy.data.collections.get('INT_Cockpit')
    skip = set(MOVE) | set(RISE_TOP) | set(SEAT) | {'CKPT_Floor', 'CKPT_FloorAft'}
    for ob in (ck.all_objects if ck else []):
        if ob.type != 'MESH' or ob.name in skip or not ob.data.vertices: continue
        M = ob.matrix_world; Mi = M.inverted()
        if undo:
            ex = ob.get('floor_ext')
            if not ex: continue
            for i, z in ex:
                p = M @ ob.data.vertices[int(i)].co; ob.data.vertices[int(i)].co = Mi @ Vector((p.x, p.y, z))
            ob.data.update(); del ob['floor_ext']; R['ext'][ob.name] = -len(ex); continue
        if ob.get('floor_ext'): continue
        zs = [(M @ v.co).z for v in ob.data.vertices]
        if not (EXT_BAND[0] <= min(zs) <= EXT_BAND[1]): continue
        if ob.data.users > 1: ob.data = ob.data.copy()
        ex = []; zt = FL_A-0.010
        for v, z in zip(ob.data.vertices, zs):
            if EXT_BAND[0] <= z <= EXT_BAND[1]:
                p = M @ v.co; ex.append([v.index, round(z, 6)]); v.co = Mi @ Vector((p.x, p.y, zt))
        ob.data.update(); ob['floor_ext'] = ex; R['ext'][ob.name] = len(ex)
    json.dump(R, open(OUT, 'w'), indent=1); return R
if __name__ == '__main__':
    result = run(undo=globals().get('MODE') == 'undo')
