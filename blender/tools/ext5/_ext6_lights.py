# DO328JET ext6 - exterior emergency lights flush + RH forward fittings (2026-10-21)
# the author: "For the emergency lights can you verify that they don't sit flush with the fuselage? There's a ring around them in renders"
#   Found: LIGHT_Emergency = dark bezel 55 mm standing 3.2 mm proud + white lens dome 8.9 mm proud. Photos (1R door, OY-NCW, N100UJ, SUN-AIR
#   'Door open', OE-LJR): a FLUSH fitting ~70 mm across - light polished rim, dark glass lens, a ring of small screws around it.
#   emerg  : the 4 lights rebuilt flush (rim 70 / lens 48 mm, rim +0.5 mm, lens dome +0.7 mm, 8 screws on a 88 mm circle), seated 2 mm
#            into the skin; heights follow the skin per vertex.
#   2LD    : ext5 R5 put 2LD on the round fitting ahead of the RH forward exit (STA 4.88 / WL 2.48) - that fitting is the RH WING INSPECTION
#            light 5LE (same plate / lens / screws as the LH light in 'window wing light closeup' and 'Door open'; the RH photos show ONE
#            fitting there). 2LD goes to the RH-only 'unidentified port' FUS_PortLow_R below it (STA 4.79 / WL 1.89: light ring, dark centre,
#            the emergency-light look), which is removed (it IS that fitting).
#   wingR  : LIGHT_WingInsp_R moved from STA 4.71 / WL 2.51 (mirror of the LH light) to the RH photo position 4.88 / 2.48 (3 photos),
#            height above the skin kept per vertex. LH light unchanged (LH photo 'Door open': ~4.72). Sim light position: cfg on deploy.
import bpy, bmesh, math, sys, json, os, time, traceback
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
T = r"C:\dev\do328jet\blender\tools\ext5"
if T not in sys.path: sys.path.insert(0, T)
import _ext5_items as I
TAG = 'EXT6_LIGHTS_R4'
EMERG = [('1LD', 1, 6.150, 2.210), ('3LD', 1, 12.480, 2.320), ('2LD', -1, None, None), ('4LD', -1, 13.670, 2.310)]
WING_R = ((4.709, 2.508), (4.880, 2.480))
R_OUT, R_LENS, R_SCREW, N_SCREW = 0.035, 0.024, 0.044, 8
# R4 (the author: "Flush with the fuselage with no rim"; R3 had the lens level with a 0.5 mm rim): NO rim - a dark glass lens 68 mm across,
# 0.3 mm proud at its edge, 0.4 mm at the centre (just clear of the skin), inside the 8-screw ring. RIM kept only as the old profile.
RIM = None
LENS = [(34.0, 0.28), (33.4, 0.33), (30.0, 0.36), (24.0, 0.38), (16.0, 0.40), (8.0, 0.41)]                              # + centre 0.41
SCREW = [(2.1, 0.05), (1.6, 0.35), (0.9, 0.55)]                                                                          # + centre 0.60
def _place(tree, S, N, Y, V, u, w, h):
    q = S + Y*u + V*w
    loc = tree.ray_cast(q + N*0.05, -N, 0.2)[0]
    return (loc if loc is not None else q) + N*h
def _revolve(tree, fr, cx, cw, prof, n, closed_profile, top_centre=None, bot_centre=None):
    """revolve a (r_mm, h_mm) profile about the surface normal at (cx, cw) in the light's surface frame -> verts, faces"""
    S, N, Y, Vv = fr; Vs = []; F = []
    for k in range(n):
        a = 2*math.pi*k/n; ca, sa = math.cos(a), math.sin(a)
        for r, h in prof: Vs.append(_place(tree, S, N, Y, Vv, cx+ca*r/1000, cw+sa*r/1000, h/1000))
    m = len(prof)
    for k in range(n):
        k2 = (k+1) % n
        for j in range(m if closed_profile else m-1):
            j2 = (j+1) % m
            F.append((k*m+j, k2*m+j, k2*m+j2, k*m+j2))
    if top_centre is not None:                                   # fan to the centre from the LAST profile ring
        c = len(Vs); Vs.append(_place(tree, S, N, Y, Vv, cx, cw, top_centre/1000))
        for k in range(n): F.append((k*m+m-1, ((k+1) % n)*m+m-1, c))
    if bot_centre is not None:                                   # fan from the FIRST profile ring (bottom)
        c = len(Vs); Vs.append(_place(tree, S, N, Y, Vv, cx, cw, bot_centre/1000))
        for k in range(n): F.append((((k+1) % n)*m, k*m, c))
    return Vs, F
def _light(tree, fr):
    parts = []
    if RIM: parts.append((_revolve(tree, fr, 0, 0, RIM, 48, True), 0))
    lens_prof = [(LENS[0][0], -2.0)] + LENS                      # side wall down into the skin, then the dome rings
    parts.append((_revolve(tree, fr, 0, 0, lens_prof, 64, False, top_centre=0.41, bot_centre=-2.0), 1))
    for k in range(N_SCREW):
        a = math.radians(22.5 + 45*k)
        sp = [(SCREW[0][0], -0.8)] + SCREW
        parts.append((_revolve(tree, fr, math.cos(a)*R_SCREW, math.sin(a)*R_SCREW, sp, 12, False, top_centre=0.60, bot_centre=-0.8), 2))
    return parts
def emerg(r):
    t = I.bvh(['FUS_Fuselage'])
    pl = bpy.data.objects.get('FUS_PortLow_R'); c2 = None
    if pl is not None:
        W = [pl.matrix_world @ v.co for v in pl.data.vertices]
        c2 = (0.5*(min(p.y for p in W)+max(p.y for p in W)), 0.5*(min(p.z for p in W)+max(p.z for p in W)))
    elif bpy.data.objects['LIGHT_Emergency'].get('ext6_2LD'):
        c2 = tuple(bpy.data.objects['LIGHT_Emergency']['ext6_2LD'])
    V = []; F = []; MI = []; out = {}
    for name, side, y, z in EMERG:
        if name == '2LD': y, z = c2
        fr = I._frame(t, y, z, side)
        for (vs, fs), mi in _light(t, fr):
            b = len(V); V += vs
            for f in fs:
                F.append(tuple(b+i for i in (f if side > 0 else f[::-1]))); MI.append(mi)
        out[name] = {'sta': round(y, 3), 'wl': round(z, 3), 'side': side, 'n': [round(x, 3) for x in fr[1]]}
    # outward winding check: the frame's (Y, V, N) is right-handed on the LH side and left-handed on the RH side -> faces reversed on RH
    me_old = bpy.data.objects['LIGHT_Emergency'].data
    o = bpy.data.objects['LIGHT_Emergency']; Mi = o.matrix_world.inverted()
    me = bpy.data.meshes.new('LIGHT_Emergency_ext6'); me.from_pydata([tuple(Mi @ v) for v in V], [], F); me.update()
    m_rim = I.mat('M_LightBezel'); m_rim.diffuse_color = (0.78, 0.79, 0.81, 1); m_rim.metallic = 0.80; m_rim.roughness = 0.30   # R2: satin metal (1.0 rendered black)
    m_lens = I.mat('M_LightLens'); m_lens.diffuse_color = (0.035, 0.038, 0.042, 1); m_lens.metallic = 0.0; m_lens.roughness = 0.06
    m_scr = I.mat('M_PortRing', (0.55, 0.55, 0.56, 1), 0.9, 0.3)
    for m in (m_rim, m_lens, m_scr): me.materials.append(m)
    for p, k in zip(me.polygons, MI): p.material_index = k
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(40))
    old_name = me_old.name; o.data = me
    if bpy.data.meshes.get(old_name + '_ext5') is None:                    # first run: keep the pre-ext6 mesh (fake user)
        me_old.name = old_name + '_ext5'; me_old.use_fake_user = True
    elif me_old.users == 0:                                               # re-run (R2 -> R3): drop the superseded ext6 mesh
        bpy.data.meshes.remove(me_old)
    me.name = old_name
    o['ext6_2LD'] = list(c2); o['tag'] = TAG
    o['detail'] = ('4 external emergency lights (TMJ Lights Fig. 48, "adjacent to each emergency exit"): 1LD LH aft of the pax door (6.15 / 2.21), '
                   '3LD LH by the Type III exit (12.48 / 2.32), 2LD RH below the wing inspection light ahead of the RH forward exit (%.3f / %.3f, '
                   'the RH-only round fitting, was FUS_PortLow_R - identity INFERRED), 4LD RH ahead of the service door (13.67 / 2.31). '
                   'ext6: FLUSH fitting as in the photos (1R door, OY-NCW, N100UJ, SUN-AIR, OE-LJR, UP-D3001): '
                   'no rim (R4): dark glass lens 68 mm flush with the skin (+0.3..0.4 mm), 8 screws on an 88 mm circle; seated 2 mm into the skin. Sizes ESTIMATED from photos.' % c2)
    if pl is not None:
        pm = pl.data; bpy.data.objects.remove(pl, do_unlink=True)
        if pm.users == 0: bpy.data.meshes.remove(pm)
        out['removed'] = 'FUS_PortLow_R'
    out['verts'] = len(me.vertices); out['faces'] = len(me.polygons)
    r['emerg'] = out
def wing_r(r):
    o = bpy.data.objects['LIGHT_WingInsp_R']
    if o.get('ext6_moved'): r['wingR'] = 'skip (already moved)'; return
    t = I.bvh(['FUS_Fuselage']); (c0, c1) = WING_R
    S0, N0, Y0, V0 = I._frame(t, c0[0], c0[1], -1); S1, N1, Y1, V1 = I._frame(t, c1[0], c1[1], -1)
    def mp(p):
        d = p - S0; u = d.dot(Y0); w = d.dot(V0)
        loc = t.ray_cast(S0 + Y0*u + V0*w + N0*0.05, -N0, 0.2)[0]
        h = (p - loc).dot(N0) if loc is not None else d.dot(N0)
        q1 = S1 + Y1*u + V1*w; loc1 = t.ray_cast(q1 + N1*0.05, -N1, 0.2)[0]
        return (loc1 if loc1 is not None else q1) + N1*h
    M = o.matrix_world.copy(); W1 = [mp(M @ v.co) for v in o.data.vertices]
    org1 = mp(M.translation.copy())
    # rotate the object frame with the surface (normal change between the two stations)
    Rq = N0.rotation_difference(N1)
    M1 = Matrix.Translation(org1) @ Rq.to_matrix().to_4x4() @ Matrix.Translation(-M.translation) @ M
    o.matrix_world = M1; M1i = M1.inverted()
    for v, p in zip(o.data.vertices, W1): v.co = M1i @ p
    o.data.update(); o['ext6_moved'] = [list(c0), list(c1)]
    o['detail'] = str(o.get('detail', '')) + (' | ext6: moved from STA 4.71 / WL 2.51 (mirror of the LH light) to the RH photo position 4.88 / 2.48 '
                                              '("1R door", OY-NCW, N100UJ - the fitting ext5 R5 had taken for 2LD); sim light position: cfg on deploy')
    r['wingR'] = {'from': list(c0), 'to': list(c1), 'origin': [round(x, 4) for x in org1], 'normal_turn_deg': round(math.degrees(N0.angle(N1)), 2)}
def check(r):
    """height of every LIGHT_Emergency / LIGHT_WingInsp_R vertex above the outer skin along the local normal (min / max, mm)"""
    t = I.bvh(['FUS_Fuselage']); res = {}
    for n in ('LIGHT_Emergency', 'LIGHT_WingInsp_R', 'LIGHT_WingInsp_L'):
        o = bpy.data.objects.get(n)
        if o is None: continue
        M = o.matrix_world; hs = []
        for v in o.data.vertices:
            p = M @ v.co; q, nn, fi, d = t.find_nearest(p, 0.1)
            if q is not None: hs.append((p - q).dot(nn))
        hs.sort(); res[n] = {'min_mm': round(hs[0]*1000, 2), 'max_mm': round(hs[-1]*1000, 2), 'p95_mm': round(hs[int(0.95*len(hs))]*1000, 2)}
    r['check'] = res
def run(args=None):
    r = {'tag': TAG}
    if bpy.context.scene.frame_current != 0: bpy.context.scene.frame_set(0)
    for k in (args or {}).get('items', ['emerg', 'wingR']):
        {'emerg': emerg, 'wingR': wing_r}[k](r)
    check(r)
    return r
# ------------------------------------------------------------------------------------------------ review (background, on a copy)
VIEWS = [('1LD', 1, 6.150, 2.210, 0.50), ('3LD', 1, 12.480, 2.320, 0.50), ('4LD', -1, 13.670, 2.310, 0.50),
         ('2LD', -1, 4.789, 1.886, 0.50), ('wingR', -1, 4.880, 2.480, 0.50), ('fwdR', -1, 4.950, 2.250, 2.40), ('wingL', 1, 4.709, 2.508, 0.50)]
def review(A):
    OUT = A['out']; os.makedirs(OUT, exist_ok=True); R = {'t0': time.time()}
    try:
        sc = bpy.context.scene; sc.frame_set(0)
        s = sc; s.render.engine = 'BLENDER_WORKBENCH'; sh = s.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
        sh.show_shadows = False; sh.show_cavity = False; sh.show_specular_highlight = True
        s.render.image_settings.file_format = 'PNG'; s.view_settings.view_transform = 'Standard'
        s.render.resolution_x = 900; s.render.resolution_y = 640; s.render.resolution_percentage = 100
        for o in bpy.data.objects:
            if o.name.startswith(('BAKE_', 'CUT', 'REF_')) or o.get('msfs_env_occluder'): o.hide_render = True
        cd = bpy.data.cameras.new('l6cam'); cam = bpy.data.objects.new('l6cam', cd); s.collection.objects.link(cam); s.camera = cam
        t = I.bvh(['FUS_Fuselage'])
        def shoot(tag):
            for nm, side, y, z, dist in VIEWS:
                S, N, Y, V = I._frame(t, y, z, side)
                eye = S + N*dist + V*dist*0.25 + Y*dist*0.10; d = (S - eye).normalized()
                q = d.to_track_quat('-Z', 'Y'); Mx = q.to_matrix().to_4x4(); Mx.translation = eye; cam.matrix_world = Mx
                cd.lens = 50; cd.clip_start = 0.01; cd.sensor_width = 36
                s.render.filepath = os.path.join(OUT, 'l6_%s_%s.png' % (nm, tag)); bpy.ops.render.render(write_still=True)
        shoot('now')
        R['run'] = run(A.get('args'))
        shoot('new')
        bpy.data.objects.remove(cam, do_unlink=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'DO328JET_review_lights.blend'), copy=True)
        R['ok'] = True
    except Exception:
        R['err'] = traceback.format_exc()[-3000:]
    R['sec'] = round(time.time()-R['t0'], 1)
    json.dump(R, open(os.path.join(OUT, 'report.json'), 'w'), indent=1, default=str)
    print('EXT6_LIGHTS', R.get('ok'), R['sec'])
if __name__ == '__main__' and '--' in sys.argv:
    review(json.load(open(sys.argv[sys.argv.index('--')+1])))
