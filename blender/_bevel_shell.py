# DO328JET - rounded edges on the pilot-set shell (texture plan item H; the author 2026-10-11: 'E looks incredible and so does H').
# Trial: 2.5 mm, 3 segments on the glareshield (tex/pilot/bevel_trial.jpg).  Applied as a NON-destructive post-build step (the builders
# regenerate these objects; the modifiers are re-added every rebuild and get applied when the area is frozen for unwrapping):
#   edges   only edges between two faces of the painted shell materials (SHELL_MATS) meeting at more than ANGLE - hole walls (M_DU_Mask),
#           slots, labels and lettering keep their sharp edges (a chamfer round a DU cut-out would open a gap at the bezel)
#   how     float edge attribute 'bevel_weight_edge' = 1 on those edges; Bevel modifier TEX_Bevel (limit WEIGHT, WIDTH, SEGMENTS, clamp
#           overlap, harden normals) + Weighted Normal TEX_WN (keep sharp)
# Idempotent (old TEX_ modifiers removed, weights recomputed).  Writes _bevel_shell.json (edges per object, faces before / after).
import bpy, bmesh, json, math, os
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_bevel_shell.json"
OBJS = ['CKPT_Panel', 'CKPT_PanelWing_L', 'CKPT_PanelWing_R', 'CKPT_WingLower_L', 'CKPT_WingLower_R', 'CKPT_Glareshield', 'CKPT_GS_Soffit',
        'CKPT_GSEar_L', 'CKPT_GSEar_R']
SHELL_MATS = {'M_CkPanel', 'M_CkLiner', 'M_GS_Top', 'M_GS_Under', 'M_CkGlare'}
WIDTH = globals().get('WIDTH', 0.0025); SEGMENTS = globals().get('SEGMENTS', 3); ANGLE = math.radians(globals().get('ANGLE_DEG', 30.0))
def run():
    R = {'objects': {}, 'width_mm': WIDTH*1000, 'segments': SEGMENTS}
    dg = bpy.context.evaluated_depsgraph_get()
    for n in OBJS:
        o = bpy.data.objects.get(n)
        if o is None: R['objects'][n] = 'missing'; continue
        for m in [m for m in o.modifiers if m.name.startswith('TEX_')]: o.modifiers.remove(m)
        me = o.data
        if me.users > 1: o.data = me = me.copy()
        mats = [s.material.name if s.material else '' for s in o.material_slots]
        bm = bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table()
        sel = []
        for e in bm.edges:
            if len(e.link_faces) != 2: continue
            f0, f1 = e.link_faces
            if mats[f0.material_index] not in SHELL_MATS or mats[f1.material_index] not in SHELL_MATS: continue
            if e.calc_face_angle(0.0) > ANGLE: sel.append(e.index)
        bm.free()
        a = me.attributes.get('bevel_weight_edge')
        if a is None: a = me.attributes.new('bevel_weight_edge', 'FLOAT', 'EDGE')
        vals = [0.0]*len(me.edges)
        for i in sel: vals[i] = 1.0
        a.data.foreach_set('value', vals)
        b = o.modifiers.new('TEX_Bevel', 'BEVEL'); b.limit_method = 'WEIGHT'; b.width = WIDTH; b.segments = SEGMENTS; b.profile = 0.5
        b.use_clamp_overlap = True; b.harden_normals = True
        w = o.modifiers.new('TEX_WN', 'WEIGHTED_NORMAL'); w.keep_sharp = True
        dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); m2 = ev.to_mesh(); nf = len(m2.polygons); ev.to_mesh_clear()
        R['objects'][n] = {'edges': len(sel), 'faces': [len(me.polygons), nf]}
    json.dump(R, open(OUT, 'w'), indent=1)
    return R
if os.path.exists(OUT): os.remove(OUT)
BEVEL = run()
