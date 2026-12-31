"""DO328JET cab5 r1b (2026-10-29 night; r1b: LH trim conformed to the lining, stub box to 14.41): cabin audit vs the D-CIRJ pano nodes (entrance pano21 / aft pano19) - interior detail batch.
the author 10-29: "When we reach the seats might as well do a cabin audit and detail with the new pano pics we have" + "work through the whole
list. If I don't respond save for review and keep working".  Nothing here is deployed without the author's "Deploy".
1. LH over-wing exit: CAB_ExitTrimL = the RH forward exit's frame placards (CAB_ExitTrimR, cpm5 from the author's photos p62 / p64: vertical
   red EXIT strip, 4-step pictogram strip, EMERGENCY EXIT WEIGHT placard) turned 180 deg about the vertical axis (text reads correctly from
   the cabin) onto the LH exit's AFT frame - where pano19 shows the EXIT / AUSGANG strip + pictograms (pictos next to the hatch).
   The RH trim sits 0.010 m forward of its hatch (5.160 vs 5.170) -> the LH copy 0.010 m aft of the LH hatch (12.252).
2. CAB_PartitionFwd: the outboard edge below the main door's forward corner moves 4 mm inside the inner skin (exterior audit pin-hole
   at STA 4.97 / WL 1.72 - the part held out of v1.49.4's seal fix, fix_seals part 2, same code).
3. CAB_Frames: the frame stubs inside / at the galley service-door opening at the sill (STA 13.85-14.41 (r1b), BL < -0.85, WL 1.745-1.80, top 1.783;
   visible under the lining since v1.49.5) are lowered to WL 1.740, under the galley floor plate (1.763) - the mesh stays closed.
Checks: overlaps of the new / moved parts with seats, lining, hatch trims, partition trim, door parts; trim-to-lining distances L vs R.
Usage: blender -b <in.blend> --factory-startup --python cab5_build.py -- <check|save> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, math, hashlib
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
R = {'mode': MODE, 'warn': []}
ZC = 2.5
def rhat(p): return Vector((p.x, 0.0, p.z - ZC)).normalized()
def wtree(o):
    me = o.evaluated_get(dg).to_mesh(); mw = o.matrix_world
    t = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); o.evaluated_get(dg).to_mesh_clear(); return t
# ---------------------------------------------------------------- 1. LH exit trim
src = bpy.data.objects['CAB_ExitTrimR']; hl = bpy.data.objects['HATCH_TypeIII_L']; hr = bpy.data.objects['HATCH_TypeIII_R']
def ybox(o):
    P = [o.matrix_world @ v.co for v in o.data.vertices]; return min(p.y for p in P), max(p.y for p in P)
r_lo, r_hi = ybox(hr); l_lo, l_hi = ybox(hl); t_lo, t_hi = ybox(src)
gap = r_lo - t_hi                                   # trim aft edge -> hatch fwd edge on the RH (0.010)
yc = ((l_hi + gap) + t_hi) / 2.0                   # rotate about z through (0, yc): y' = 2 yc - y  ->  t_hi -> l_hi + gap
M = Matrix.Translation(Vector((0, yc, 0))) @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Translation(Vector((0, -yc, 0)))
me = src.data.copy(); me.name = 'CAB_ExitTrimL'
me.transform(src.matrix_world)
# r1b: the RH trim sits on CAB_SidewallPanels_R (8 mm proud of the lining); the LH exit's aft frame has no panel -> keep each vertex's
# height above its RH mounting surface but measure it from the LH lining: h_v = signed distance to the RH panel surface (world), then
# after the 180 deg turn move the vertex along the LH lining normal so its signed distance to CAB_Liner = h_v.
TP = wtree(bpy.data.objects['CAB_SidewallPanels_R']); H = []
for v in me.vertices:
    loc, n, i, d = TP.find_nearest(v.co, 0.05)
    if loc is None: H.append(None); continue
    nn = n if n.x > 0 else -n                      # RH wall: inboard normal points +x
    H.append((v.co - loc).dot(nn))
me.transform(M); me.update()
TLz = wtree(bpy.data.objects['CAB_Liner']); adj = []
for v, h in zip(me.vertices, H):
    if h is None: continue
    loc, n, i, d = TLz.find_nearest(v.co, 0.05)
    if loc is None: continue
    nn = n if n.x < 0 else -n                      # LH wall: inboard normal points -x
    cur = (v.co - loc).dot(nn); v.co = v.co - nn * (cur - h); adj.append(cur - h)
me.update()
R['trimL_conform'] = {'verts': len(adj), 'shift_mm_min_med_max': [round(min(adj) * 1e3, 2), round(sorted(adj)[len(adj) // 2] * 1e3, 2), round(max(adj) * 1e3, 2)] if adj else None,
                      'h_mm_min_max': [round(min(x for x in H if x is not None) * 1e3, 2), round(max(x for x in H if x is not None) * 1e3, 2)]}
ob = bpy.data.objects.new('CAB_ExitTrimL', me)
for c in src.users_collection: c.objects.link(ob)
for k in src.keys():
    if k not in ('detail',): ob[k] = src[k]
ob['detail'] = ('LH over-wing exit, frame aft of the hatch: vertical red EXIT strip, 4-step pictogram strip, EMERGENCY EXIT WEIGHT placard '
                '(cab5 r1: CAB_ExitTrimR turned 180 deg about the vertical axis; position from the D-CIRJ aft pano node 19)')
vl.update()
P = [v.co for v in me.vertices]
R['trimL'] = {'sta': [round(min(p.y for p in P), 4), round(max(p.y for p in P), 4)], 'bl': [round(min(p.x for p in P), 4), round(max(p.x for p in P), 4)],
              'wl': [round(min(p.z for p in P), 4), round(max(p.z for p in P), 4)], 'yc': round(yc, 4), 'gap_mm': round(gap * 1e3, 1)}
# distance trim -> lining, L vs R (same placement on the wall?)
lin = bpy.data.objects['CAB_Liner']; TL = wtree(lin)
def dist_stats(o):
    ds = []
    for v in list(o.data.vertices)[::4]:
        w = o.matrix_world @ v.co; h = TL.find_nearest(w, 0.05)
        ds.append(h[3] * 1e3 if h[0] is not None else 99.0)
    ds.sort(); return [round(ds[0], 2), round(ds[len(ds) // 2], 2), round(ds[-1], 2)]
R['trim_to_liner_mm'] = {'R': dist_stats(src), 'L': dist_stats(ob)}
# ---------------------------------------------------------------- 2. partition corner
fz = bpy.data.objects['FUS_Fuselage']; TF = wtree(fz)
po = bpy.data.objects['CAB_PartitionFwd']; pm = po.data; pw = po.matrix_world; pinv = pw.inverted(); moved = []
for v in pm.vertices:
    w = pw @ v.co; r = rhat(w); rr = math.hypot(w.x, w.z - ZC)
    if rr < 1.0: continue
    org = Vector((0.0, w.y, ZC)) + r * 1.45
    l1, n1, i1, d1 = TF.ray_cast(org, -r, 0.6)
    if l1 is None: continue
    l2, n2, i2, d2 = TF.ray_cast(l1 - r * 1e-5, -r, 0.1)
    if l2 is None: continue
    ins = (l2 - w).dot(r)
    if ins < 0.003:
        nwv = l2 - r * 0.004; moved.append([round(x, 4) for x in w] + [round((nwv - w).length * 1e3, 1)])
        v.co = pinv @ nwv
pm.update()
R['partition_fwd'] = {'moved': len(moved), 'max_mm': max([m[3] for m in moved] or [0]), 'verts': moved[:20], 'users': pm.users}
# ---------------------------------------------------------------- 3. frame stubs at the service-door sill
fr = bpy.data.objects['CAB_Frames']; fm = fr.data; fw = fr.matrix_world; finv = fw.inverted(); low = []
if fm.users > 1: R['warn'].append('CAB_Frames mesh shared %d' % fm.users)
for v in fm.vertices:
    w = fw @ v.co
    if 13.85 <= w.y <= 14.41 and w.x < -0.85 and 1.745 <= w.z <= 1.80:     # r1b: + the frame at 14.38 (aft corner)
        low.append([round(x, 4) for x in w]); v.co = finv @ Vector((w.x, w.y, 1.740))
fm.update()
R['frame_stubs'] = {'verts_lowered': len(low), 'sample': low[:12]}
# ---------------------------------------------------------------- checks
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
def ov(a, names):
    Ta = wtree(a); out = {}
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None or o.type != 'MESH': continue
        k = len(Ta.overlap(wtree(o)))
        if k: out[n] = k
    return out
near_trim = [o.name for o in bpy.data.objects if o.type == 'MESH' and o.name != 'CAB_ExitTrimL' and not o.hide_render and (o.name.startswith(('CAB_', 'HATCH_TypeIII_L')))]
# bbox prefilter
def bbx(o):
    P = [o.matrix_world @ Vector(c) for c in o.bound_box]; return [min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)]
lo, hi = bbx(ob)
near_trim = [n for n in near_trim if (lambda b: all(b[0][i] <= hi[i] + 0.02 and b[1][i] >= lo[i] - 0.02 for i in range(3)))(bbx(bpy.data.objects[n]))]
R['trimL_overlaps'] = ov(ob, near_trim); R['trimL_near'] = near_trim
R['trimR_overlaps_ref'] = ov(src, [n for n in [o.name for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('CAB_', 'HATCH_TypeIII_R')) and o.name != 'CAB_ExitTrimR'] if (lambda b: all(b[0][i] <= bbx(src)[1][i] + 0.02 and b[1][i] >= bbx(src)[0][i] - 0.02 for i in range(3)))(bbx(bpy.data.objects[n]))])
# hatch L swing vs the new trim (hatch_typeiii_l clip, every 5 frames)
hits = {}
for F in range(0, 101, 5):
    sc.frame_set(F); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
    n_ = len(wtree(bpy.data.objects['HATCH_TypeIII_L']).overlap(wtree(ob)))
    for ch in ('HATCH_TypeIII_L_Trim',):
        c = bpy.data.objects.get(ch)
        if c: n_ += len(wtree(c).overlap(wtree(ob)))
    if n_: hits[F] = n_
sc.frame_set(0); vl.update()
R['hatchL_vs_trimL'] = hits or 0
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1)[:3000])
