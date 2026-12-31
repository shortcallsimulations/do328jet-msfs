# DO328JET v0.61 (2026-10-13) - F/O side furnishing = the captain's side mirrored.
# the author (v0.60 sim test): "I believe I misspoke when I said the FO side side panel shouldn't be symytrical. It should match the captains
# side just without the tiller and document door".  Pipeline: _fix61 step 4.56 (replaces build_rhwall.py), after build_lhpanel SIDE='L'
# and 'R' (4.45 - the RH wall panel, no alcove), build_handmic (4.5) and build_lhside (4.55); registration UNDONE here (panel frame) like
# build_lhside, so the mirrored console / lid are lifted by _register apply like the LH ones (CKPT_SideConsole_R STRETCH, CKPT_StowageLid_R
# SHIFT).  Each LH part is copied with x -> -x (object matrix S M S, mesh x negated, faces reversed): console (short, STA 3.32-3.90, navy
# top), stowage lid, inner-face trim, open stowage unit, cup holder, CB panel, stowage door.  Not mirrored: tiller + placard, document door
# / alcove (LH only).  Deleted (old RH generic parts): the long console (to STA 4.54), crew-mask niche + mask, old cup holder, old CB panel,
# document-box dividers, the raised moulded panel of build_rhwall (v0.59j) - its place is the mirrored stowage door.  Idempotent.
import bpy, bmesh, time
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
T0 = time.time(); S = Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0))
PAIRS = ['SideConsole', 'StowageLid', 'ConsoleTrim', 'StowUnit', 'CupHolder', 'SideCBPanel', 'StowDoor']
OLD_R = ['CKPT_%s_R' % n for n in PAIRS]+['CKPT_CrewMask_R', 'CKPT_MaskNiche_R', 'CKPT_DocBoxDividers_R', 'CKPT_Flashlight_R']
R = {'warn': [], 'deleted': [], 'made': []}
def kill(n):
    o = bpy.data.objects.get(n)
    if o is None: return
    for ch in list(o.children): kill(ch.name)
    me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True); R['deleted'].append(n)
    if me is not None and me.users == 0: bpy.data.meshes.remove(me)
for n in OLD_R: kill(n)
bpy.context.view_layer.update()
for base in PAIRS:
    src = bpy.data.objects.get('CKPT_%s_L' % base)
    if src is None: R['warn'].append('no CKPT_%s_L' % base); continue
    nm = 'CKPT_%s_R' % base
    me = src.data.copy(); me.name = nm
    if me.has_custom_normals: me.free_normals_split() if hasattr(me, 'free_normals_split') else None
    bm = bmesh.new(); bm.from_mesh(me)
    for v in bm.verts: v.co.x = -v.co.x
    bmesh.ops.reverse_faces(bm, faces=bm.faces, flip_multires=False)
    bm.to_mesh(me); bm.free(); me.update()
    o = bpy.data.objects.new(nm, me)
    for c in src.users_collection: c.objects.link(o)
    o.matrix_world = S @ src.matrix_world @ S
    for k in src.keys():
        if k in ('reg_dz', 'floor_dz'): continue
        try: o[k] = src[k]
        except Exception: pass
    d = str(src.get('detail', ''))
    o['detail'] = ("F/O side (v0.61, the author: 'match the captains side just without the tiller and document door'): the LH part mirrored - " + d)[:1800]
    o['mirror_of'] = src.name
    R['made'].append(nm)
bpy.context.view_layer.update()
# ---- checks: overlaps of the new RH parts with the RH wall panel / lining / each other / neighbours, and the same for the LH originals
def tree(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    T_ = BVHTree.FromPolygons([oe.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return T_
def overlaps(side):
    made = ['CKPT_%s_%s' % (b, side) for b in PAIRS]
    oth = ['CKPT_SidePanel_'+side, 'CKPT_Liner', 'CKPT_HandMic_'+side, 'CKPT_MicHolder_'+side, 'CKPT_MicCord_'+side, 'CKPT_EFBMount_'+side,
           'CKPT_Seat_'+side, 'CKPT_SeatArm_%s_Out' % side, 'CKPT_ConsoleFwd_'+side, 'CKPT_Reveal_SideWin_'+side]
    TT = {n: tree(bpy.data.objects[n]) for n in made if bpy.data.objects.get(n)}
    X = {}
    for a, ta in TT.items():
        for b in oth+[m for m in made if m != a]:
            o = bpy.data.objects.get(b)
            if o is None or o.type != 'MESH' or (b in made and b < a): continue
            k = len(ta.overlap(TT[b] if b in TT else tree(o)))
            if k: X[a.replace('CKPT_', '')+'|'+b.replace('CKPT_', '')] = k
    return X
R['overlaps_R'] = overlaps('R'); R['overlaps_L'] = overlaps('L')
# symmetry of the two wall panels (RH = LH mirrored if the lining is symmetric): x of the panel faces at a few points
def panel_x(side, y, z):
    o = bpy.data.objects.get('CKPT_SidePanel_'+side)
    if o is None: return None
    sg = 1.0 if side == 'L' else -1.0; T_ = tree(o)
    h = T_.ray_cast(Vector((sg*0.60, y, z)), Vector((sg, 0, 0)), 0.8)
    return round(abs(h[0].x), 4) if h[0] is not None else None
R['panel_x'] = {'%.2f/%.2f' % (y, z): [panel_x('L', y, z), panel_x('R', y, z)] for y, z in ((3.40, 2.55), (3.95, 2.60), (4.25, 2.45), (4.40, 2.70))}
R['t'] = round(time.time()-T0, 1)
RHMIRROR = R
result = R
