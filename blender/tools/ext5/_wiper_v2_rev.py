# DO328JET wiper v2 review (background on a copy of the main file): install v2, clearance over the sweep, new wiper mask (review folder),
# renders from the solved photo cameras at the photo poses (+ wiper-only masks) and close-up views, review .blend copy.
import bpy, bmesh, sys, json, math, os, time, traceback, importlib
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
T = r"C:\dev\do328jet\blender\tools\ext5"
if T not in sys.path: sys.path.insert(0, T)
A = json.load(open(sys.argv[sys.argv.index('--')+1])); OUT = A['out']; os.makedirs(OUT, exist_ok=True)
R = {'t0': time.time()}
sc = bpy.context.scene; sc.frame_set(0)
WL = bpy.data.objects['FUS_Wiper_L']; WR = bpy.data.objects['FUS_Wiper_R']
SHELL = ['FUS_Fuselage', 'FUS_WinRetainer_L', 'FUS_WinRetainer_R', 'FUS_WinScrews_L', 'FUS_WinScrews_R', 'GLASS_Cockpit', 'PROBE_TAT', 'PROBE_AOA_L', 'PROBE_AOA_R']
def shell_bvh(Mi):
    dg = bpy.context.evaluated_depsgraph_get(); V = []; P = []
    for n in SHELL:
        o = bpy.data.objects.get(n)
        if o is None: continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); Mo = o.matrix_world; b = len(V)
        V += [Mi @ (Mo @ v.co) for v in me.vertices]; P += [[b+i for i in p.vertices] for p in me.polygons]; ev.to_mesh_clear()
    return BVHTree.FromPolygons(V, P, all_triangles=False)
def clearance(o, sweep):
    """min (vertex z - surface z under it) over the sweep, per material, in the wiper's local frame (surface = first hit from above)"""
    M = o.matrix_world; t = shell_bvh(M.inverted()); me = o.data; sg = 1 if o.name.endswith('L') else -1
    mats = [m.name for m in me.materials]; vm = {}
    for p in me.polygons:
        for i in p.vertices: vm.setdefault(i, mats[p.material_index])
    out = {}
    for a in range(0, int(sweep)+1, 3):
        Rm = Matrix.Rotation(math.radians(sg*a), 3, 'Z')
        for v in me.vertices:
            q = Rm @ v.co
            hit = t.ray_cast(Vector((q.x, q.y, q.z+0.3)), Vector((0, 0, -1)), 0.6)
            # surface under the vertex = first hit BELOW the vertex: cast from the vertex itself
            hb = t.ray_cast(Vector((q.x, q.y, q.z+0.0005)), Vector((0, 0, -1)), 0.5)
            above = t.ray_cast(Vector((q.x, q.y, q.z)), Vector((0, 0, 1)), 0.3)
            m = 'head_base(seated)' if (math.hypot(v.co.x, v.co.y) < 0.025 and v.co.z < 0.045) else vm.get(v.index, '?')
            r = out.setdefault(m, {'min_gap_mm': 9e9, 'inside': 0, 'worst': None})
            if above[0] is not None and (hb[0] is None or (above[0].z - q.z) < 0.3):
                # a surface above the vertex: inside the shell if the first surface below is far / missing
                pass
            if hb[0] is not None:
                g = (q.z - hb[0].z)*1000
                if g < r['min_gap_mm']: r['min_gap_mm'] = round(g, 2); r['worst'] = [a, [round(x, 4) for x in q]]
            if hit[0] is not None and hit[0].z > q.z + 0.0002: r['inside'] += 1
    return out
try:
    import _wiper_v2 as W; importlib.reload(W)
    R['install'] = W.install()
    # build_rain v2 (UVs of the panes in the moved wiper frame, mask from the true lip ends, clip keys) -> mask into the review folder
    src = open(A.get('build_rain', r"C:\dev\do328jet\blender\tools\ext5\build_rain_v2.py")).read()
    g = {'__name__': '__build_rain__', 'RAIN_TEX_DIR': OUT}; exec(compile(src, 'build_rain_v2', 'exec'), g); R['build_rain'] = g.get('result')
    R['keys'] = {n: list(bpy.data.objects[n]['anim_keys']) for n in ('FUS_Wiper_L', 'FUS_Wiper_R')}
    R['clear_after_rain'] = {n: clearance(bpy.data.objects[n], max(abs(float(k)) for k in bpy.data.objects[n]['anim_keys'])) for n in ('FUS_Wiper_L', 'FUS_Wiper_R')}
    # renders
    s = sc; s.render.engine = 'BLENDER_WORKBENCH'; sh = s.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
    sh.show_shadows = False; sh.show_cavity = False; s.render.image_settings.file_format = 'PNG'; s.view_settings.view_transform = 'Standard'
    for o in bpy.data.objects:
        if o.name.startswith(('BAKE_', 'CUT', 'REF_')) or o.get('msfs_env_occluder'): o.hide_render = True     # occluder: invisible in the sim
    cd = bpy.data.cameras.new('wv2cam'); cam = bpy.data.objects.new('wv2cam', cd); s.collection.objects.link(cam); s.camera = cam
    M0 = {o.name: o.matrix_world.copy() for o in (WL, WR)}
    def pose(a):
        for o, sg in ((WL, 1.0), (WR, -1.0)): o.matrix_world = M0[o.name] @ Matrix.Rotation(math.radians(sg*a), 4, 'Z')
    def shoot(path, wipers_only=False):
        if wipers_only:
            hr = {o.name: o.hide_render for o in bpy.data.objects}
            for o in bpy.data.objects:
                if o.type in ('MESH', 'CURVE'): o.hide_render = o.name not in ('FUS_Wiper_L', 'FUS_Wiper_R')
            s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'
        s.render.filepath = path; bpy.ops.render.render(write_still=True)
        if wipers_only:
            s.render.film_transparent = False; s.render.image_settings.color_mode = 'RGB'
            for o in bpy.data.objects:
                if o.name in hr: o.hide_render = hr[o.name]
    for cname, c in A['cams'].items():
        Rr = c['R']; Xc = Vector(Rr[0]); Yc = -Vector(Rr[1]); Zc = -Vector(Rr[2])
        cam.matrix_world = Matrix(((Xc.x, Yc.x, Zc.x, c['C'][0]), (Xc.y, Yc.y, Zc.y, c['C'][1]), (Xc.z, Yc.z, Zc.z, c['C'][2]), (0, 0, 0, 1)))
        cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.lens = c['f']*36.0/c['W']
        cd.shift_x = -c['cx']/c['W']; cd.shift_y = c['cy']/c['W']; cd.clip_start = 0.05; cd.clip_end = 400.0
        s.render.resolution_x = c['W']; s.render.resolution_y = c['H']; s.render.resolution_percentage = 100
        pose(c['pose']); shoot(os.path.join(OUT, 'v2_%s.png' % cname)); shoot(os.path.join(OUT, 'v2m_%s.png' % cname), True)
    def look(eye, tgt):
        e = Vector(eye); d = (Vector(tgt)-e).normalized(); q = d.to_track_quat('-Z', 'Y'); Mx = q.to_matrix().to_4x4(); Mx.translation = e; return Mx
    s.render.resolution_x = 1100; s.render.resolution_y = 760
    for v in A['views']:
        cam.matrix_world = look(v['eye'], v['tgt']); cd.type = 'PERSP'; cd.lens = v.get('lens', 50); cd.shift_x = cd.shift_y = 0.0; cd.clip_start = 0.01
        sh.show_backface_culling = bool(v.get('cull', False))
        for a in v['angles']:
            pose(a); shoot(os.path.join(OUT, 'v2v_%s_%03d.png' % (v['name'], a)))
    pose(0); sh.show_backface_culling = False
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'DO328JET_review_wiper_v2.blend'), copy=True)
    R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-3000:]
R['sec'] = round(time.time()-R['t0'], 1)
json.dump(R, open(os.path.join(OUT, 'report.json'), 'w'), indent=1, default=str)
print('WIPER_V2_REV', R.get('ok'), R['sec'])
