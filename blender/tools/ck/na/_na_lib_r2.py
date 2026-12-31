# Interior normals pass A (v0.91, 2026-10-20; the author: "Go for it" on the clean-up pass).  Survey fs_v091a/b found the v0.80 frame
# surrounds / A-post lining / gs8 end pieces / doc alcove fill smooth-shaded across 90 deg profile corners (corner normals up to 60 deg
# off the face = the 'wrinkled' look in the sim) and with islands whose faces point opposite ways (strain up to 172 deg), and the roof
# hatch reveal inside out.  Fix per object, geometry untouched:
#   1. every face island made consistent (bmesh recalc_face_normals); closed islands keep it outward, open sheets are turned to face
#      the nearer crew eye (area vote; eye BL +-0.466 / STA 4.15 / WL 3.163, centre faces the centre eye);
#   2. sharp edges by angle (ANGLE deg) - the exporter writes corner normals (glTF export_normals), so the sim gets the hard edges.
import bpy, bmesh, math
from mathutils import Vector
ANGLE = 40.0
EYES = {'L': Vector((0.466, 4.15, 3.163)), 'R': Vector((-0.466, 4.15, 3.163)), 'C': Vector((0.0, 4.15, 3.163))}
# r2: the gs8 end pieces (CKPT_GSCloseout_L/R) are left out - the eye vote turned their box face away (dark in the review); they are
# rebuilt in step B.  Openings' reveal bands face the opening's centre (EYE_OVERRIDE), not the crew eye.
TARGETS = ['CKPT_WFWindshield_L', 'CKPT_WFWindshield_R', 'CKPT_WFSideWin_L', 'CKPT_WFSideWin_R', 'CKPT_WFAPost_L', 'CKPT_WFAPost_R',
           'CKPT_DocAlcoveFill', 'CKPT_Reveal_RoofHatch']
EYE_OVERRIDE = {'CKPT_Reveal_RoofHatch': Vector((0.0, 4.575, 3.63))}
def eye_for(x):
    return EYES['C'] if abs(x) < 0.03 else (EYES['L'] if x > 0 else EYES['R'])
def islands(bm):
    seen = set(); out = []
    for f in bm.faces:
        if f.index in seen: continue
        stack = [f]; isl = []; seen.add(f.index)
        while stack:
            g = stack.pop(); isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        out.append(isl)
    return out
def fix_object(ob, angle=ANGLE):
    me = ob.data
    if me.users > 1: raise RuntimeError('shared mesh ' + me.name)
    M = ob.matrix_world; R = M.to_3x3().inverted().transposed()
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.faces.index_update()
    rep = {'islands': 0, 'closed': 0, 'flipped_islands': 0, 'faces': len(bm.faces)}
    for isl in islands(bm):
        rep['islands'] += 1
        edges = {e for f in isl for e in f.edges}
        closed = all(len(e.link_faces) == 2 for e in edges)
        bmesh.ops.recalc_face_normals(bm, faces=isl)
        if closed: rep['closed'] += 1; continue
        vote = 0.0; ov = EYE_OVERRIDE.get(ob.name)
        for f in isl:
            c = M @ f.calc_center_median(); n = (R @ f.normal).normalized()
            vote += f.calc_area() * (1.0 if n.dot((ov if ov is not None else eye_for(c.x)) - c) > 0 else -1.0)
        if vote < 0:
            bmesh.ops.reverse_faces(bm, faces=isl); rep['flipped_islands'] += 1
    bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(angle))
    rep['sharp_edges'] = sum(1 for v in (me.attributes['sharp_edge'].data if 'sharp_edge' in me.attributes else []) if v.value)
    return rep
def strain_stats(ob):
    me = ob.data; cn = [Vector(c.vector) for c in me.corner_normals]; g30 = g50 = 0; mx = 0.0
    for p in me.polygons:
        s = 0.0
        if p.use_smooth:
            for li in p.loop_indices:
                d = max(-1.0, min(1.0, p.normal.dot(cn[li]))); s = max(s, math.degrees(math.acos(d)))
        g30 += s > 30; g50 += s > 50; mx = max(mx, s)
    return {'gt30': g30, 'gt50': g50, 'max': round(mx, 1)}
