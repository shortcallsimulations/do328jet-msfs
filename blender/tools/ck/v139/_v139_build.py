# DO328JET v1.39 (2026-10-27) - footwell r3 skid plates + control column r1 (the author: plates "look much better"; column: "Photo pose = rest",
# then "Build v1.39").  Cloud: fw3/plate3.py (plates), col/col1.py (column), v139/payload_v139.py.
#   - CKPT_PedalChannel_L1/L2/R1/R2 deleted -> CKPT_SkidPlate_* + CKPT_SkidPlateScrews_* (5 mm plates, TMJ p.10)
#   - CKPT_Column_L/R: new mesh (straight 80 x 90 column, base STA 3.570, 10.7 deg top-forward lean to the hub, coaxial head round the roll
#     axis), origin = new pitch pivot (BL +-0.466, STA 3.570, WL 1.987); Yoke / shaker children keep their world matrices
#   - CKPT_StickShaker_L/R: rotated by the lean onto the new column forward face; CKPT_ColumnBoot_L/R: +0.2246 STA
#   - CKPT_PedalBox_L/R: aft part (STA > 3.0) +0.185 aft; CKPT_PedalCrank_* / CKPT_PedalPlacard_* +0.185 (the author: "That looks much better")
#   blender -b <main copy> --factory-startup --python _v139_build.py -- <payload.json> <out.blend> <report.json>
import bpy, bmesh, sys, json, math
import numpy as np
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; PAY, OUT, REP = a
P = json.load(open(PAY)); D = bpy.data; R = {'errors': []}; TAG = P['tag']
bpy.context.scene.frame_set(0)
def obj(n):
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n)
    return o
def mesh_from(name, verts, faces, fmat, mats, sharp_deg, offset=(0, 0, 0)):
    me = D.meshes.new(name); bm = bmesh.new(); off = Vector(offset)
    vs = [bm.verts.new(Vector(v) - off) for v in verts]; bm.verts.ensure_lookup_table(); nf = 0; bad = 0
    for f, k in zip(faces, fmat):
        try:
            fc = bm.faces.new([vs[i] for i in f]); fc.material_index = k; fc.smooth = True; nf += 1
        except ValueError: bad += 1
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.normal_update(); lim = math.radians(sharp_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > lim: e.smooth = False
    bm.to_mesh(me); bm.free()
    for mn in mats:
        m = D.materials.get(mn)
        if m is None: R['errors'].append('material ' + mn)
        me.materials.append(m)
    return me, nf, bad
# 1 delete the old pedal channels
R['deleted'] = []
for n in P['delete']:
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n); continue
    if o.children: R['errors'].append('has children ' + n); continue
    me = o.data; D.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0: D.meshes.remove(me)
    R['deleted'].append(n)
# 2 skid plates (world coordinates, identity transform)
R['added'] = {}
for j in P['add']:
    if D.objects.get(j['name']): R['errors'].append('exists ' + j['name']); continue
    me, nf, bad = mesh_from(j['name'], j['verts'], j['faces'], j['fmat'], j['mats'], j.get('sharp_deg', 40.0))
    o = D.objects.new(j['name'], me); D.collections[j.get('coll', 'INT_Cockpit')].objects.link(o)
    o['detail_v139'] = TAG + 'footwell r3 skid plate (TMJ Furnishing p.10: 5 mm black frame, darker insert, corner pads + screws)'
    R['added'][j['name']] = [len(me.vertices), nf, bad]
bpy.context.view_layer.update()
# 3 column, shaker, boot
S = P['shaker']; th = S['lean']; c, s_ = math.cos(th), math.sin(th)
R['column'] = {}
for side, j in P['column'].items():
    col = obj(j['name'])
    if col is None: continue
    if col.parent is not None or tuple(col.rotation_euler) != (0, 0, 0) or tuple(col.scale) != (1, 1, 1):
        R['errors'].append('column transform not plain ' + side); continue
    kids = {ch.name: ch.matrix_world.copy() for ch in col.children}
    # shaker: world-space rigid transform of its mesh (rotate by the lean round p0, move to p1)
    sh = obj('CKPT_StickShaker_' + side)
    if sh is not None:
        Mw = sh.matrix_world.copy(); Mi = Mw.inverted(); me = sh.data
        for v in me.vertices:
            w = Mw @ v.co; dy, dz = w.y - S['p0'][0], w.z - S['p0'][1]
            w2 = Vector((w.x, S['p1'][0] + c * dy - s_ * dz, S['p1'][1] + s_ * dy + c * dz)); v.co = Mi @ w2
        me.update(); sh['detail_v139'] = TAG + 'moved with the column r1 (rotated %.1f deg onto the new forward face)' % math.degrees(th)
    old = col.data; old_mats = [m.name if m else None for m in old.materials]
    if old_mats != j['mats']: R['errors'].append('column mats %s %s' % (side, old_mats))
    me, nf, bad = mesh_from(j['name'] + '_r1', j['verts'], j['faces'], j['fmat'], j['mats'], j['sharp_deg'], offset=j['origin'])
    col.data = me
    if old.users == 0: D.meshes.remove(old)
    me.name = j['name']
    loc0 = tuple(col.location); col.location = Vector(j['origin']); bpy.context.view_layer.update()
    for n, mw in kids.items():
        ch = D.objects[n]; ch.matrix_world = mw
    bpy.context.view_layer.update()
    dev = max(max(abs(a_ - b_) for ra, rb in zip(D.objects[n].matrix_world, mw) for a_, b_ in zip(ra, rb)) for n, mw in kids.items()) if kids else 0
    col['detail'] = ('Control column r1 (v1.39, photos pano / I-AIRX / N259DS): straight 80 x 90 mm column (r 14) from the floor at STA 3.570 '
                     'leaning 10.7 deg forward up to the wheel hub (parked = full forward, TMJ down spring; rest pose = photo pose), fixed '
                     'coaxial head r 46 mm round the roll axis; origin = pitch pivot below the floor; clip yoke_pitch RX +-10 deg (ESTIMATED)')
    col['detail_v139'] = TAG + 'column r1, pivot STA 3.3454 -> 3.570'
    R['column'][side] = {'loc0': [round(x, 4) for x in loc0], 'loc': [round(x, 4) for x in col.location], 'verts': len(me.vertices),
                         'faces': nf, 'bad': bad, 'kids': list(kids), 'kid_dev': dev}
    b = obj('CKPT_ColumnBoot_' + side)
    if b is not None:
        if b.parent is not None: R['errors'].append('boot parented ' + side)
        b.location.y += P['boot_dy']; b['detail_v139'] = TAG + 'moved %.4f aft with the column base' % P['boot_dy']
        R['column'][side]['boot'] = [round(x, 4) for x in b.location]
bpy.context.view_layer.update()
# 4 pedal-adjust box r1 (the author: "That looks much better"): rounded aft end + aft face (world STA > sta0) move aft by dx, crank + placard follow
PB = P.get('pedalbox'); R['pedalbox'] = {}
if PB:
    for n in PB['boxes']:
        o = obj(n)
        if o is None: continue
        me = o.data; M = o.matrix_world; Mi = M.inverted(); k = 0
        for v in me.vertices:
            w = M @ v.co
            if w.y > PB['sta0']: v.co = Mi @ Vector((w.x, w.y + PB['dx'], w.z)); k += 1
        me.update(); o['detail_v139'] = TAG + 'pedal-adjust box aft end %.3f further aft (photos: box reaches back to beside the column)' % PB['dx']
        R['pedalbox'][n] = k
    for n in PB['rigid']:
        o = obj(n)
        if o is None: continue
        if o.parent is not None: R['errors'].append('parented ' + n); continue
        o.location.y += PB['dx']; o['detail_v139'] = TAG + 'moved %.3f aft with the pedal box aft face' % PB['dx']; R['pedalbox'][n] = round(o.location.y, 4)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
json.dump(R, open(REP, 'w'), indent=1); print('V139', R['errors'])
