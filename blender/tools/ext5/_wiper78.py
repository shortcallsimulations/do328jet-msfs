# DO328JET ext5 - wiper sweep review (2026-10-21; the author: "yes you can widen if that's more accurate").  Background job on a COPY:
#   1. blade-end margin to the windshield pane edge + wiper penetration into skin / retainer / screws vs sweep angle (LH; RH mirror)
#   2. in this copy: build_rain.py with SWEEP = args['sweep'] (mask written to the review folder, not the package) + re-drape of the
#      hub / lower arm over the wider sweep (_ext5_items2.drape_wiper) + clearance check
#   3. renders of the wipers posed at the old / new stroke end from the solved photo cameras (q1 '3102 more nose shape', q4 'nose shape')
#   usage: blender -b <main.blend> --python _wiper78.py -- <args.json>
import bpy, bmesh, sys, json, math, os, time, traceback
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
T = r"C:\dev\do328jet\blender\tools\ext5"
if T not in sys.path: sys.path.insert(0, T)
A = json.load(open(sys.argv[sys.argv.index('--')+1])); OUT = A['out']; os.makedirs(OUT, exist_ok=True)
R = {'t0': time.time(), 'file': bpy.data.filepath}
sc = bpy.context.scene; sc.frame_set(0)
WL = bpy.data.objects['FUS_Wiper_L']; WR = bpy.data.objects['FUS_Wiper_R']; G = bpy.data.objects['GLASS_Cockpit']
def dg(): return bpy.context.evaluated_depsgraph_get()
def bvh_world(names):
    V = []; P = []
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None: continue
        ev = o.evaluated_get(dg()); me = ev.to_mesh(); M = o.matrix_world; b = len(V)
        V += [M @ v.co for v in me.vertices]; P += [[b+i for i in p.vertices] for p in me.polygons]; ev.to_mesh_clear()
    return BVHTree.FromPolygons(V, P, all_triangles=False)
def blade_ends(o):
    mats = [m.name for m in o.data.materials]
    rub = [o.data.vertices[i].co for p in o.data.polygons if mats[p.material_index] == 'M_WiperRubber' for i in p.vertices]
    bx0, bx1 = min(v.x for v in rub), max(v.x for v in rub); by = sum(v.y for v in rub)/len(rub); bz = min(v.z for v in rub)
    return Vector((bx0+0.004, by, bz)), Vector((bx1-0.004, by, bz))
def pane_2d(o, matname):
    """outer pane faces of GLASS_Cockpit in the wiper's local frame -> list of 2-D triangles + boundary segments"""
    Mi = o.matrix_world.inverted() @ G.matrix_world; Z = (o.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    me = G.data; mi = {m.name: i for i, m in enumerate(me.materials) if m}
    Rg = G.matrix_world.to_3x3(); tris = []; ecount = {}
    for p in me.polygons:
        if p.material_index != mi.get(matname): continue
        if (Rg @ p.normal).normalized().dot(Z) < 0.9: continue                    # outer face only
        vs = [tuple((Mi @ me.vertices[i].co)[:2]) for i in p.vertices]
        for k in range(1, len(vs)-1): tris.append((vs[0], vs[k], vs[k+1]))
        for k in range(len(p.vertices)):
            e = tuple(sorted((p.vertices[k], p.vertices[(k+1) % len(p.vertices)]))); ecount[e] = ecount.get(e, 0)+1
    segs = [(tuple((Mi @ me.vertices[a].co)[:2]), tuple((Mi @ me.vertices[b].co)[:2])) for (a, b), c in ecount.items() if c == 1]
    return tris, segs
def inside(t, q):
    (ax, ay), (bx, by), (cx, cy) = t; x, y = q
    d1 = (x-bx)*(ay-by)-(ax-bx)*(y-by); d2 = (x-cx)*(by-cy)-(bx-cx)*(y-cy); d3 = (x-ax)*(cy-ay)-(cx-ax)*(y-ay)
    return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))
def segdist(q, s):
    (ax, ay), (bx, by) = s; x, y = q; dx, dy = bx-ax, by-ay; L = dx*dx+dy*dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((x-ax)*dx+(y-ay)*dy)/L)); px, py = ax+t*dx, ay+t*dy
    return math.hypot(x-px, y-py)
def margin(tris, segs, q):
    d = min(segdist(q, s) for s in segs)
    return d if any(inside(t, q) for t in tris) else -d
try:
    # ------------------------------------------------------------------ 1. margins + penetration vs angle (LH)
    tris, segs = pane_2d(WL, 'M_WSOut_L'); PB, PA = blade_ends(WL)
    R['pane'] = {'tris': len(tris), 'segs': len(segs)}
    shell = bvh_world(['FUS_Fuselage', 'FUS_WinRetainer_L', 'FUS_WinScrews_L'])
    M = WL.matrix_world; Z = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
    rows = []
    for ang in range(60, 101, 1):
        Rm = Matrix.Rotation(math.radians(ang), 4, 'Z')
        qb = (Rm @ PB); qa = (Rm @ PA)
        mb = margin(tris, segs, (qb.x, qb.y)); ma = margin(tris, segs, (qa.x, qa.y))
        pen = 0.0; npen = 0
        for v in WL.data.vertices:
            if math.hypot(v.co.x, v.co.y) < 0.15: continue                       # hub / lower arm: draped separately
            p = M @ (Rm @ v.co)
            loc = shell.ray_cast(p + Z*0.25, -Z, 0.25)[0]
            if loc is not None:
                dd = (loc - p).dot(Z)
                if dd > 0.0005: npen += 1; pen = max(pen, dd)
        rows.append({'ang': ang, 'inner_end_margin_mm': round(mb*1000, 1), 'outer_end_margin_mm': round(ma*1000, 1), 'pen_verts': npen, 'pen_mm': round(pen*1000, 1)})
    R['margins'] = rows
    # ------------------------------------------------------------------ 2. apply the new sweep in this copy
    SW = float(A['sweep'])
    src = open(r"C:\dev\do328jet\blender\build_rain.py").read()
    assert 'SWEEP = 72.0' in src
    src = src.replace('SWEEP = 72.0', 'SWEEP = %.1f' % SW).replace('TEX_DIR = r"C:\\dev\\msfs\\DO328-Jet\\PackageSources\\SimObjects\\Airplanes\\Dornier328Jet\\texture"', 'TEX_DIR = r"%s"' % OUT)
    assert ('TEX_DIR = r"%s"' % OUT) in src
    g = {'__name__': '__build_rain__'}; exec(compile(src, 'build_rain.py', 'exec'), g); R['build_rain'] = g.get('result')
    import _ext5_items2 as I2
    R['clear_before_drape'] = {n: I2.wiper_clearance(n) for n in ('FUS_Wiper_L', 'FUS_Wiper_R')}
    R['drape'] = {n: I2.drape_wiper(n) for n in ('FUS_Wiper_L', 'FUS_Wiper_R')}
    R['clear_after_drape'] = {n: I2.wiper_clearance(n) for n in ('FUS_Wiper_L', 'FUS_Wiper_R')}
    R['keys'] = {n: list(bpy.data.objects[n]['anim_keys']) for n in ('FUS_Wiper_L', 'FUS_Wiper_R')}
    # ------------------------------------------------------------------ 3. renders from the photo cameras
    s = sc; s.render.engine = 'BLENDER_WORKBENCH'; sh = s.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
    sh.show_shadows = False; sh.show_cavity = False; s.render.image_settings.file_format = 'PNG'; s.render.film_transparent = False
    s.view_settings.view_transform = 'Standard'
    for o in bpy.data.objects:
        if o.name.startswith(('BAKE_', 'CUT', 'REF_')): o.hide_render = True
    cd = bpy.data.cameras.new('w78cam'); cam = bpy.data.objects.new('w78cam', cd); s.collection.objects.link(cam); s.camera = cam
    M0 = {o.name: o.matrix_world.copy() for o in (WL, WR)}
    for cname, c in A['cams'].items():
        Rr = c['R']; Xc = Vector(Rr[0]); Yc = -Vector(Rr[1]); Zc = -Vector(Rr[2])          # rows: R, -U, F  ->  cam X = R, Y = U, Z = -F
        Mc = Matrix(((Xc.x, Yc.x, Zc.x, c['C'][0]), (Xc.y, Yc.y, Zc.y, c['C'][1]), (Xc.z, Yc.z, Zc.z, c['C'][2]), (0, 0, 0, 1)))
        cam.matrix_world = Mc; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.lens = c['f']*36.0/c['W']
        cd.shift_x = -c['cx']/c['W']; cd.shift_y = c['cy']/c['W']; cd.clip_start = 0.05; cd.clip_end = 400.0     # principal point (W/2+cx, H/2+cy)
        s.render.resolution_x = c['W']; s.render.resolution_y = c['H']; s.render.resolution_percentage = 100
        for ang in A['angles']:
            for o, sg in ((WL, 1.0), (WR, -1.0)):
                o.matrix_world = M0[o.name] @ Matrix.Rotation(math.radians(sg*ang), 4, 'Z')
            s.render.filepath = os.path.join(OUT, 'w_%s_%03d.png' % (cname, ang)); bpy.ops.render.render(write_still=True)
            if A.get('masks'):                                                      # wipers alone, transparent film -> alpha mask
                hr = {o.name: o.hide_render for o in bpy.data.objects}
                for o in bpy.data.objects:
                    if o.type in ('MESH', 'CURVE'): o.hide_render = o.name not in ('FUS_Wiper_L', 'FUS_Wiper_R')
                s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'
                s.render.filepath = os.path.join(OUT, 'm_%s_%03d.png' % (cname, ang)); bpy.ops.render.render(write_still=True)
                s.render.film_transparent = False; s.render.image_settings.color_mode = 'RGB'
                for o in bpy.data.objects:
                    if o.name in hr: o.hide_render = hr[o.name]
    for o in (WL, WR): o.matrix_world = M0[o.name]
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'DO328JET_review_wiper.blend'), copy=True)
    R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-3000:]
R['sec'] = round(time.time()-R['t0'], 1)
json.dump(R, open(os.path.join(OUT, 'report.json'), 'w'), indent=1, default=str)
print('WIPER78 done', R.get('ok'), R.get('sec'))
