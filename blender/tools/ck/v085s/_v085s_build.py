# DO328JET v0.85s review build r2 (background): crew seats +30 mm outboard to the yoke columns (BL 0.466; boots already there),
# knob-only click boxes on the power levers; clearance and CDU sight-line checks.  Writes _v085s_build.json, saves the review copy.
import bpy, bmesh, math, json, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
T = r"C:\dev\do328jet\blender\tools\ck\v085s"
D = bpy.data; dg = bpy.context.evaluated_depsgraph_get
R = {'file': D.filepath}
DX = 0.030
def ob(n): return D.objects.get(n)
def bvh(o):
    d = dg(); oe = o.evaluated_get(d); me = oe.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); b = BVHTree.FromBMesh(bm); bm.free(); oe.to_mesh_clear(); return b
SEAT = sorted(o.name for o in D.objects if o.get('tag') == 'crewseat_v3')
BOOTS = ['CKPT_ColumnBoot_L', 'CKPT_ColumnBoot_R']
NEAR = ['CKPT_ConsoleTrim_L', 'CKPT_SideConsole_L', 'CKPT_SidePanel_L', 'CKPT_StowageLid_L', 'CKPT_Pedestal', 'CKPT_PedestalTrim', 'CKPT_DocPocket',
        'CKPT_Floor', 'CKPT_FloorAft', 'CKPT_FloorSide_L', 'CKPT_Liner', 'CKPT_NLGHump', 'CKPT_ObserverBack', 'CKPT_ObserverPan', 'CKPT_Rack_L',
        'CKPT_WalkwayRisers', 'CKPT_Tiller', 'CKPT_EFB_L', 'CKPT_EFBMount_L', 'CKPT_Column_L', 'CKPT_Column_R',
        'CKPT_ConsoleTrim_R', 'CKPT_SideConsole_R', 'CKPT_SidePanel_R', 'CKPT_StowageLid_R', 'CKPT_FloorSide_R', 'CKPT_Rack_R']
NEAR = [n for n in NEAR if ob(n)]
side = lambda n: 1.0 if (n.endswith('_L') or '_L_' in n) else -1.0
def contacts(names):
    nb = {n: bvh(ob(n)) for n in NEAR}; out = {}
    for n in names:
        b = bvh(ob(n))
        for m, bm_ in nb.items():
            if m == n: continue
            k = len(b.overlap(bm_))
            if k: out['%s x %s' % (n, m)] = k
    return out
def arm_sweep(names):
    out = {}
    for n in names:
        o = ob(n); keys = list(o.get('anim_keys', [])); r0 = o.rotation_euler.x
        for i, k in enumerate(keys):
            o.rotation_euler.x = r0 + math.radians(k); bpy.context.view_layer.update()   # anim_keys in degrees
            c = contacts([n]); out['%s key%d (%.0f deg)' % (n, i, k)] = c
        o.rotation_euler.x = r0
    bpy.context.view_layer.update(); return out
ARMS = [n for n in SEAT if '_SeatArm_' in n]
R['seat_objs'] = SEAT
R['pre_contacts'] = contacts(SEAT + BOOTS)
R['pre_arms'] = arm_sweep(ARMS)
R['pre_loc'] = {n: list(ob(n).location) for n in SEAT + BOOTS}
for n in SEAT: ob(n).location.x += DX * side(n)
# r2: the column boots are NOT moved - their mesh already sits centred on the columns (BL +-0.466, mesh offset 30 mm from the object
# origin at +-0.436 since the v0.77 column move); r1 moved the origin and pushed the boot 30 mm into the column (38 contacts)
bpy.context.view_layer.update()
R['post_loc'] = {n: list(ob(n).location) for n in SEAT + BOOTS}
R['post_contacts'] = contacts(SEAT + BOOTS)
R['post_arms'] = arm_sweep(ARMS)
for n in SEAT: ob(n)['v085s_dx'] = round(ob(n).location.x - R['pre_loc'][n][0], 4)
# ---- power-lever click boxes: knob only (faces M_PedPwrKnob / M_PedKnobRing in the lever's own frame), ending 0.7 mm inboard of the G/A cap
mat = D.materials.get('M_OH_Click')
R['click'] = {}
for s in 'LR':
    L = ob('CKPT_PED_PWR_' + s); me = L.data; G = ob('CKPT_PED_PWR_%s_TOGA' % s)
    lo = [1e9] * 3; hi = [-1e9] * 3
    for f in me.polygons:
        if L.material_slots[f.material_index].name in ('M_PedPwrKnob', 'M_PedKnobRing'):
            for i in f.vertices:
                v = me.vertices[i].co
                for k in range(3): lo[k] = min(lo[k], v[k]); hi[k] = max(hi[k], v[k])
    inv = L.matrix_world.inverted(); gb = [inv @ (G.matrix_world @ Vector(c)) for c in G.bound_box]
    gx0, gx1 = min(v.x for v in gb), max(v.x for v in gb)
    if gx1 < (lo[0] + hi[0]) / 2:  lo[0] = max(lo[0], gx1 + 0.0007)          # G/A cap on the -x end: start inboard of it
    else:                          hi[0] = min(hi[0], gx0 - 0.0007)          # on the +x end
    # r2: knob CORE, not the knob's bounding box - MSFS picks a node by its bounding box (axis-aligned once the lever is rotated), so a
    # box round the whole knob grew past the knob silhouette and took the CDU bottom row (CLR / DEL / X Y Z) from MAX CLIMB forward.
    # 24 x 24 mm section round the knob axis (knob 44 mm dia) stays inside the silhouette from the pilot eye at every lever angle
    # (_v085s_cand2.json: no other control captured that the knob does not already hide; 70-95 % of the visible knob clickable).
    HALF = 0.012; yc = (lo[1] + hi[1]) / 2; zc = (lo[2] + hi[2]) / 2
    x0, x1, y0, y1, z0, z1 = lo[0], hi[0], yc - HALF, yc + HALF, zc - HALF, zc + HALF
    nm = 'CKPT_PED_PWR_%s_Click' % s
    old = ob(nm)
    if old: D.objects.remove(old, do_unlink=True)
    m2 = D.meshes.new(nm); bm = bmesh.new()
    vv = [bm.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    bmesh.ops.convex_hull(bm, input=vv); bm.to_mesh(m2); bm.free()
    o2 = D.objects.new(nm, m2); [c.objects.link(o2) for c in L.users_collection]
    o2.parent = L; o2.matrix_parent_inverse = Matrix.Identity(4); o2.matrix_basis = Matrix.Identity(4)
    o2.data.materials.append(mat)
    for k in ('reg_dz', 'cr_dz'):
        if k in L.keys(): o2[k] = L[k]
    o2['msfs_node'] = 1; o2['control'] = 'PWR_' + s; o2['kind'] = 'click'; o2['part'] = 'click spot'
    o2['detail'] = ('v0.85s r2 (the author 2026-10-19: "click spot on throttle seems a bit too big can\'t hit some buttons on the CDU because of it"): '
                    'invisible mouse box = the core of the %s power-lever knob (24 x 24 mm round the knob axis) (blade / hub no longer clickable), ends inboard of the G/A cap; '
                    'make_cfg quad_components clicks on this node' % s)
    R['click'][nm] = [round(v, 4) for v in (x0, x1, y0, y1, z0, z1)]
bpy.context.view_layer.update()
# ---- sight lines from the pilot eye to the CDU keys, levers at each detent: blocked by the whole lever (old click area) vs the knob box
keys = sorted(o.name for o in D.objects if o.name.startswith('CKPT_PED_CDU_') and o.type == 'MESH' and o.get('msfs_node') and not o.name.endswith(('_Lit', '_Leg')))
DET = {'CUT OFF': 55.0, 'IDLE': 41.3, 'MAX CRUISE': 1.1, 'MAX CLIMB': -9.2, 'TAKE OFF': -30.8}
R['sight'] = {}
for eyen, eye in (('eye_old', Vector((0.436, 4.150, 3.163))), ('eye_new', Vector((0.466, 4.150, 3.163)))):
    for dn, deg in DET.items():
        rs = {}
        for s in 'LR': L = ob('CKPT_PED_PWR_' + s); rs[s] = L.rotation_euler.x; L.rotation_euler.x = math.radians(deg)
        bpy.context.view_layer.update()
        lev = [bvh(ob('CKPT_PED_PWR_' + s)) for s in 'LR'] + [bvh(ob('CKPT_PED_PWR_%s_%s' % (s, p))) for s in 'LR' for p in ('LATCH', 'TOGA')]
        clk = [bvh(ob('CKPT_PED_PWR_%s_Click' % s)) for s in 'LR']
        bl_old = []; bl_new = []
        for kn in keys:
            k = ob(kn); c = k.matrix_world @ (sum((Vector(v) for v in k.bound_box), Vector()) / 8)
            d = c - eye; L_ = d.length; d.normalize()
            if any((b.ray_cast(eye, d, L_ - 0.002)[0] is not None) for b in lev): bl_old.append(kn.replace('CKPT_PED_CDU_', ''))
            if any((b.ray_cast(eye, d, L_ - 0.002)[0] is not None) for b in clk): bl_new.append(kn.replace('CKPT_PED_CDU_', ''))
        R['sight']['%s %s' % (eyen, dn)] = {'whole_lever': bl_old, 'knob_box': bl_new}
        for s in 'LR': ob('CKPT_PED_PWR_' + s).rotation_euler.x = rs[s]
    bpy.context.view_layer.update()
R['n_keys'] = len(keys)
json.dump(R, open(os.path.join(T, '_v085s_build.json'), 'w'), indent=1, default=str)
bpy.ops.wm.save_mainfile()
print('V085S_BUILD_DONE')
