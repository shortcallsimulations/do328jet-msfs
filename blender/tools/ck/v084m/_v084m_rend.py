# DO328JET v0.84 model review M1: close-up renders (background, nothing saved).  args after '--': OUT_DIR TAG
# Look-at cameras built from the model itself (fastener heads found by material, so the same views work before and after the build).
import bpy, bmesh, math, os, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
OUT, TAG = argv[0], argv[1]
os.makedirs(OUT, exist_ok=True)
D = bpy.data
EYE_C, EYE_F = Vector((0.436, 4.15, 3.163)), Vector((-0.436, 4.15, 3.163))

def look(name, eye, tgt, fov, W=1400, H=1000):
    eye, tgt = Vector(eye), Vector(tgt)
    f = (tgt - eye).normalized(); up = Vector((0, 0, 1))
    if abs(f.dot(up)) > 0.98: up = Vector((0, -1, 0))
    x = f.cross(up).normalized(); y = f.cross(x).normalized()
    fpx = (W / 2) / math.tan(math.radians(fov) / 2)
    return {'name': '%s_%s' % (name, TAG), 'R': [list(x), list(y), list(f)], 'C': list(eye), 'f': fpx, 'W': W, 'H': H, 'cx': 0.0, 'cy': 0.0,
            'clip': 0.01, 'clip_end': 20}

def heads(oname, mats, nmin=0, nmax=10 ** 6, rmax=0.0055):
    o = D.objects[oname]; me = o.data; ml = [m.name if m else '' for m in me.materials]
    bm = bmesh.new(); bm.from_mesh(me); seen = set(); out = []
    for f in bm.faces:
        if f.index in seen or ml[f.material_index] not in mats: continue
        st = [f]; comp = []; seen.add(f.index); mn = ml[f.material_index]
        while st:
            g = st.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen and ml[h.material_index] == mn: seen.add(h.index); st.append(h)
        co = [v.co for g in comp for v in g.verts]; c = sum(co, Vector()) / len(co)
        n = Vector()
        for g in comp: n += g.normal * g.calc_area()
        r = max((p - c).length for p in co)
        if nmin <= len(comp) <= nmax and r < rmax and n.length > 0:
            out.append((o.matrix_world @ c, (o.matrix_world.to_3x3() @ n).normalized(), o.matrix_world.to_3x3() @ Vector((1, 0, 0))))
    bm.free()
    return out

def center(oname):
    o = D.objects[oname]; return sum((o.matrix_world @ Vector(b) for b in o.bound_box), Vector()) / 8

CAMS = []
def close(name, oname, mats, pick, dist=0.16, side=0.05, fov=9, **kw):
    hs = heads(oname, mats, **kw)
    if not hs: print('NO HEADS', oname); return
    c, n, xa = sorted(hs, key=pick)[0]
    CAMS.append(look(name, c + n * dist + xa.normalized() * side, c, fov))

close('oh_dzus', 'OH_ICEFUEL_Panel', {'M_OH_Dzus'}, lambda h: -h[0].y)
close('oh_phil', 'OH_CVR_Panel', {'M_OH_Screw'}, lambda h: h[0].x)
close('oh_small', 'OH_PRESS_Panel', {'M_OH_Screw'}, lambda h: h[0].x, rmax=0.0035)
close('ped_sel', 'CKPT_PED_SELECT', {'M_PedScrew'}, lambda h: -h[0].x, dist=0.14, side=0.06)
close('ped_aft', 'CKPT_PED_TRIM', {'M_PedDzus'}, lambda h: h[0].x, dist=0.14)
close('ped_audio', 'CKPT_PED_AUDIO_L', {'M_PedKnob'}, lambda h: h[0].x, nmin=40, rmax=0.0045, dist=0.14)
CAMS.append(look('oh_ice_wide', EYE_C, center('OH_ICEFUEL_Panel'), 17))
CAMS.append(look('oh_cvr_wide', EYE_F, center('OH_CVR_Panel'), 13))
sel = center('CKPT_PED_SELECT'); CAMS.append(look('ped_sel_wide', sel + Vector((0.12, 0.16, 0.20)), sel, 34))
trim = center('CKPT_PED_TRIM'); CAMS.append(look('ped_aft_wide', trim + Vector((0.14, 0.22, 0.32)), trim, 30))
ar = D.objects['GS_FGP_YD_ArrowR']; a = ar.matrix_world.translation.copy()
CAMS.append(look('fgp_rh', a + Vector((0.06, 0.26, 0.10)), a + Vector((0.004, 0, 0)), 9))
CAMS.append(look('fgp_rh_side', a + Vector((-0.10, 0.12, 0.06)), a + Vector((0.006, 0, 0)), 9))
g = {'__name__': '__main__', 'CAMS': CAMS, 'OUT': OUT, 'MODES': ['mat'], 'HIDE': ['CAB_FCD_Door', 'CAB_PartitionFwd', 'CAB_PartitionFwdTrim', 'CAB_BulkheadEntranceL']}
exec(open(r"C:\dev\do328jet\blender\tools\ck\cr\rend_photocam_far.py", encoding='utf-8').read(), g)
print('V084M_REND_DONE', TAG, len(CAMS))
