# v1.57 REVIEW build step 2 (2026-11-12, livery r3 round - the author's in-sim squawks): runs on top of the audit r1 review copy
# (tools\ck\audit\audit_fix_r1.py) in the background, saves a COPY (compressed, base / new md5).  Main never saved.
#   blender -b <audit_r1.blend or main> --python v157_build.py -- <gd_uv_r5.json> <out.blend>
# 1  gear doors: UV_TEX of the 10 doors from gd_uv_r5.json (cloud door_uv_r5.py: Poisson unwrap in the FUS template pinned to the skin
#    round each hole; r1's islands were folded in a zigzag -> streaky normals / smeared paint, unpaintable in a kit)
# 2  radome joint: FUS_Radome's aft end ring (world STA > 2.0455) 3 mm aft: the 4 mm open slot to FUS_Fuselage (STA 2.048 / 2.052) -> 1 mm
# 3  light reflectors (M_LightReflector, wing-inspection / wingtip / tail lights): mirror chrome (metallic 1, roughness 0.15) read as a
#    dark dome behind the clear lens -> metallic 0.5, roughness 0.35 (the lens itself: exporter GLASS_OVR, light frost)
# 4  EMP_DorsalFin: face-area weighted custom normals (wrinkly shading in some light)
import bpy, sys, json, hashlib, time, traceback
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; UVJ, OUT = a[0], a[1]
R = {'src': bpy.data.filepath, 't0': time.strftime('%H:%M:%S')}
def _md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R['base_md5'] = _md5(bpy.data.filepath)
try:
    U = json.load(open(UVJ)); R['doors'] = {}
    for n, loops in U.items():
        o = bpy.data.objects[n]; me = o.data
        if me.users > 1: raise RuntimeError(n + ' mesh shared')
        if len(me.loops) != len(loops): raise RuntimeError('%s loops %d vs %d' % (n, len(me.loops), len(loops)))
        if o.get('tex_slots') is None: raise RuntimeError(n + ' has no tex_slots (gear-door build v1.56 missing)')
        lay = me.uv_layers['UV_TEX']; lay.data.foreach_set('uv', [c for uv in loops for c in uv])
        o['gd_uv'] = 'v1.57 r5 2026-11-12: UV_TEX = Poisson unwrap in the FUS template pinned to the skin (cloud door_uv_r5.py)'
        R['doors'][n] = len(loops)
    o = bpy.data.objects['FUS_Radome']; me = o.data; M = o.matrix_world; Mi = M.inverted()
    if me.users > 1 or len(o.modifiers): raise RuntimeError('FUS_Radome shared / modifiers')
    mv = 0
    for v in me.vertices:
        w = M @ v.co
        if w.y > 2.0455: v.co = Mi @ (w + Vector((0.0, 0.003, 0.0))); mv += 1
    me.update(); R['radome_ring_verts'] = mv
    if not 50 < mv < 5000: raise RuntimeError('radome ring verts %d' % mv)
    o['radome_gap'] = 'v1.57 2026-11-12: aft end ring 3 mm aft (joint slot 4 mm -> 1 mm)'
    m = bpy.data.materials['M_LightReflector']; R['reflector_was'] = [m.metallic, m.roughness]
    m.metallic = 0.5; m.roughness = 0.35
    for nd in (m.node_tree.nodes if m.use_nodes and m.node_tree else []):
        if nd.type == 'BSDF_PRINCIPLED':
            nd.inputs['Metallic'].default_value = 0.5; nd.inputs['Roughness'].default_value = 0.35
    # 4  EMP_DorsalFin (the author: 'in certain light it can look a little bit wrinkly'): smooth-shaded over uneven quads (aspect 99th pct 120:1,
    #    85 non-planar quads, neighbouring vertex normals 7.6 deg apart at the 90th pct) -> face-area weighted custom normals (Weighted Normal
    #    modifier, keep sharp, applied); geometry / UVs unchanged
    o = bpy.data.objects['EMP_DorsalFin']; me = o.data
    if me.users > 1 or len(o.modifiers): raise RuntimeError('EMP_DorsalFin shared / modifiers')
    import math
    def vjump(me):
        vn = [v.normal.copy() for v in me.vertices]
        js = sorted(math.degrees(vn[e.vertices[0]].angle(vn[e.vertices[1]], 0.0)) for e in me.edges)
        return round(js[int(0.9 * len(js))], 2)
    R['dorsal_vjump90_before'] = vjump(me)
    wn = o.modifiers.new('WN', 'WEIGHTED_NORMAL'); wn.mode = 'FACE_AREA'; wn.weight = 50; wn.keep_sharp = True; wn.thresh = 0.01
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]): bpy.ops.object.modifier_apply(modifier=wn.name)
    R['dorsal_custom_normals'] = me.has_custom_normals
    if not me.has_custom_normals: raise RuntimeError('dorsal fin: no custom normals after Weighted Normal')
    o['dorsal_normals'] = 'v1.57 2026-11-12: face-area weighted custom normals (Weighted Normal, keep sharp) - wrinkly shading'
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['new_md5'] = _md5(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-2500:]
json.dump(R, open(OUT + '.json', 'w'), indent=1); print('V157_BUILD', R.get('ok'))
