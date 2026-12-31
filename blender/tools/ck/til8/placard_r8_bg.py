# DO328JET tiller placard r8 (2026-10-22, the author's close-up photo: "Can you read the placard?") - background edit of CKPT_TillerPlacard.
#   photo text: PRESS TO STEER / LEFT 80 deg <- arc with a centre dot -> RIGHT 80 deg / PUSH KNOB TO / DISCONNECT PEDAL / STEERING,
#   white on the dark plate with a thin white rounded border.  Ours lacked the 80 deg, the centre dot and the border, and had RIGHT above
#   the arrow / LEFT below it.  Edit in the placard's local frame (mm): LEFT / RIGHT words moved beside the arrow ends (both just below),
#   '80' + degree sign added after each, a dot at the arc's middle, a 0.6 mm border 1.6 mm inside the plate edge.  Position unchanged
#   (the photo matches it: forward of the tiller, the knob appears over its corner from the seat).
# usage: blender -b <main.blend> --python placard_r8_bg.py -- <out.blend>
import bpy, bmesh, sys, os, json, math, hashlib, traceback
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]
D = bpy.data; R = {}
MM = 0.001; ZT = 0.82 * MM
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def text_mesh(body, cap_h):
    """flat glyph mesh (XY, metres) for body, scaled so the digit '8' cap height = cap_h; returns (verts, faces), left edge at x=0, baseline y=0"""
    cu = D.curves.new('TMP_PLTXT', 'FONT'); cu.body = body; cu.size = 1.0
    try: cu.fill_mode = 'FRONT'
    except Exception: pass
    ob = D.objects.new('TMP_PLTXT', cu); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); oe = ob.evaluated_get(dg); me = oe.to_mesh()
    V = [v.co.copy() for v in me.vertices]; Fc = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    # reference: the '8' alone
    cu8 = D.curves.new('TMP_PL8', 'FONT'); cu8.body = '8'; cu8.size = 1.0; ob8 = D.objects.new('TMP_PL8', cu8); bpy.context.scene.collection.objects.link(ob8)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); oe8 = ob8.evaluated_get(dg); m8 = oe8.to_mesh()
    h8 = max(v.co.y for v in m8.vertices) - min(v.co.y for v in m8.vertices); oe8.to_mesh_clear()
    for o_ in (ob, ob8): D.objects.remove(o_)
    for c_ in (cu, cu8): D.curves.remove(c_)
    s = cap_h / h8; x0 = min(v.x for v in V)
    return [((v.x - x0) * s, v.y * s) for v in V], Fc
try:
    R['base_md5'] = md5(D.filepath)
    pl = D.objects['CKPT_TillerPlacard']; me = pl.data
    mats = [m.name for m in me.materials]; TW = mats.index('M_PL_TxtW')
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    def word_faces(xr, yr):
        return [f for f in bm.faces if f.material_index == TW and xr[0] < f.calc_center_median().x / MM < xr[1] and yr[0] < f.calc_center_median().y / MM < yr[1]]
    fl = word_faces((-33, -20), (-1.5, 4.5)); fr = word_faces((20, 34), (10, 14.5))
    vl = {v for f in fl for v in f.verts}; vr = {v for f in fr for v in f.verts}
    def ext(vs): return [min(v.co.x for v in vs) / MM, max(v.co.x for v in vs) / MM, min(v.co.y for v in vs) / MM, max(v.co.y for v in vs) / MM]
    eL, eR = ext(vl), ext(vr); R['left_before'] = [round(c, 2) for c in eL]; R['right_before'] = [round(c, 2) for c in eR]
    cap = eL[3] - eL[2]                                           # glyph height of LEFT (mm)
    num_v, num_f = text_mesh('80°', cap * MM)
    wnum = max(p[0] for p in num_v) / MM; gap = 1.2
    YB = 1.2                                                      # baseline of both words (just below the arc ends at y 7)
    # LEFT 80: right end at x -21.5 ; RIGHT 80: left end at x 21.5
    wl = (eL[1] - eL[0]) + gap + wnum; xl0 = -21.5 - wl
    wr = (eR[1] - eR[0]) + gap + wnum; xr0 = 21.5
    if xl0 < -42.5 or xr0 + wr > 42.5: raise RuntimeError('words do not fit: %.1f %.1f' % (xl0, xr0 + wr))
    for v in vl: v.co.x += (xl0 - eL[0]) * MM; v.co.y += (YB - eL[2]) * MM
    for v in vr: v.co.x += (xr0 - eR[0]) * MM; v.co.y += (YB - eR[2]) * MM
    def add_flat(V2, F2, ox, oy):
        vv = [bm.verts.new((ox * MM + x, oy * MM + y, ZT)) for (x, y) in V2]
        for f in F2:
            try: nf = bm.faces.new([vv[i] for i in f]); nf.material_index = TW
            except ValueError: pass
    add_flat(num_v, num_f, xl0 + (eL[1] - eL[0]) + gap, YB)
    add_flat(num_v, num_f, xr0 + (eR[1] - eR[0]) + gap, YB)
    # centre dot on the arc (arc top y = 7 + 3.4)
    dot = [(0.9 * math.cos(2 * math.pi * k / 16) * MM, (10.4 + 0.9 * math.sin(2 * math.pi * k / 16)) * MM) for k in range(16)]
    add_flat(dot, [list(range(16))], 0.0, 0.0)
    # border: rounded rectangle ring 0.6 mm wide, outer edge 1.6 mm inside the plate (plate 90 x 54, corner r 3)
    def rr(hw, hh, r, n=6):
        pts = []
        for (cx, cy, a0) in ((hw - r, hh - r, 0), (-hw + r, hh - r, 90), (-hw + r, -hh + r, 180), (hw - r, -hh + r, 270)):
            for k in range(n + 1): t = math.radians(a0 + 90 * k / n); pts.append(((cx + r * math.cos(t)) * MM, (cy + r * math.sin(t)) * MM))
        return pts
    ro = rr(45 - 1.6, 27 - 1.6, 2.4); ri = rr(45 - 2.2, 27 - 2.2, 1.8)
    vo = [bm.verts.new((x, y, ZT)) for (x, y) in ro]; vi = [bm.verts.new((x, y, ZT)) for (x, y) in ri]
    for k in range(len(vo)):
        k2 = (k + 1) % len(vo); nf = bm.faces.new([vo[k], vo[k2], vi[k2], vi[k]]); nf.material_index = TW
    for f in bm.faces:
        if f.material_index == TW:
            f.normal_update()
            if f.normal.z < 0: f.normal_flip()
    R['left_after'] = [round(c, 2) for c in ext(vl)]; R['right_after'] = [round(c, 2) for c in ext(vr)]; R['num_w_mm'] = round(wnum, 2); R['cap_mm'] = round(cap, 2)
    bm.to_mesh(me); bm.free(); me.update()
    pl['detail'] = ("Tiller placard (the author's close-up photo): black, white border, 'PRESS TO STEER', LEFT 80° <- arc with centre dot -> RIGHT 80°, "
                    "'PUSH KNOB TO DISCONNECT PEDAL STEERING'")
    pl['plc_r8'] = True
    R['faces'] = len(me.polygons)
    if os.path.normcase(os.path.dirname(OUT)) == os.path.normcase(os.path.dirname(D.filepath)) or 'review' in OUT.lower():
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=OUT); R['new_md5'] = md5(OUT); R['ok'] = True
    else: raise RuntimeError('out must sit next to the main file or under a review folder')
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(OUT + '.json', 'w'), indent=1); print('PLC_DONE', R.get('ok'), R.get('err', '')[-300:])
