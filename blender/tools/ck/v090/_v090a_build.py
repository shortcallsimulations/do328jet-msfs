# DO328JET v0.90a - cockpit squawks from the author's v0.89 sim check (2026-10-20), batch A.  Review / apply patch for the live or a background
# session; every section edits objects IN PLACE (names, parents, props, clips kept).  ARGS: {'do': [sections], 'scr': blender dir}.
#   knob     PULL TO CAGE lettering 1.25 -> 1.8 mm cap ('pull to cage text could be bigger'; product photo: the legend fills the face)
#   gear     tools/ck/v090/_gp7_build.py = gp6 without the lens bezels ('bezels ... way too large ... no bezel at all'; UNLK no longer clipped)
#   gscncl   GS CNCL placards: white border inset 0.6 mm from the plate edge (it reached the edge: 'borders ... extend past the placard')
#   lc60     LC-60 button legends x1.44 (cap 1.25 -> 1.8 mm; data-sheet face drawing: RESET ~8 mm wide on the 10.6 mm button)
#   cdh      CD-850 'TUNE' 1.0 mm left of its leader line (product photo: clear gap; they nearly touched)
#   mic      hand mic + holder 44 mm down onto the side-window frame (they were 2-5 cm inside the rebuilt window-frame lining; R also 2 mm
#            inboard), holder 0.7-0.9 mm off the lining; cord top follows
#   airflow  AIRFLOW / mic face back into the panel wing (the author: 'Face back in the panel' = v0.76 position, 105 mm forward), the navy recess
#            boxes CKPT_AirflowRecess_L/R retired (hide_render), cord bottom follows the jack
#   soffit   glareshield underside: front edge 4 mm into the panel (no gap line), M_CkGlare roughness 0.4 -> 0.7, M_GS_Under -> 0.8,
#            M_GS_Label -> 0.75 (the sim mirrored the TCAS ALRT label in the glossy underside)
#   fgp      GP-300 (GS_FGP) 4.6 mm back along the glareshield face normal: plate ~0.5 mm, frame ~2.4 mm proud ('should sit flush')
#   reveal   windshield-bottom reveal band: lower vertices that stood in front of the panel face (over the PFD top band) 4 mm behind it
import bpy, bmesh, math, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A_ = globals().get('ARGS', {}) or {}
SCR = A_.get('scr', r"C:\dev\do328jet\blender")
TOOLS = os.path.join(SCR, 'tools', 'ck', 'v090')
DO = set(A_.get('do', ['knob', 'gear', 'gscncl', 'lc60', 'cdh', 'mic', 'airflow', 'soffit', 'fgp', 'reveal']))
R_ = {'do': sorted(DO)}
G_ = {}
for f_ in ('eng_lib.py', 'ctl_lib.py', 'legend_lib.py'):
    exec(compile(open(os.path.join(SCR, f_), encoding='utf-8').read(), f_, 'exec'), G_)
MB, Acc, prism, circ, T, mm, text_vfm, mat = (G_[k] for k in ('MB', 'Acc', 'prism', 'circ', 'T', 'mm', 'text_vfm', 'mat'))
def own(o):
    if o.data.users > 1: o.data = o.data.copy()
    return o.data
def py_panel(z): return 3.167 - 0.140535 * (z - 2.703)          # main panel plane (gs8)
# ------------------------------------------------------------------------------------------------ knob
if 'knob' in DO:
    ADI = bpy.data.objects['CKPT_StbyADI']; W = ADI.matrix_world.copy(); KX, KY = 35.0, -35.0
    kn = bpy.data.objects['CKPT_StbyADI_KNOB']; Wk = W @ T(KX, KY, 0.0)
    kmb = MB(); ka = Acc(Wk, kmb)
    ka.add(prism(circ(6.3, 64), 12.8, 23.0, bev=0.9, nb=3, mats=('M_STBY_Knob',)*3), True)
    ka.add(prism(circ(7.0, 64), 12.8, 14.2, bev=0.4, nb=2, mats=('M_STBY_Knob',)*3), True)
    for t_, y_ in (('PULL', 2.35), ('TO', 0.0), ('CAGE', -2.35)): ka.add(text_vfm(t_, 1.8, 0.0, y_, 23.03, 'M_OH_KnobLine', wmax=8.2))
    me = bpy.data.meshes.new(kn.name+'_v90'); Wi = Wk.inverted()
    me.from_pydata([tuple(Wi @ Vector(v)) for v in kmb.v], [], kmb.f); me.update()
    names = []
    for n_ in kmb.m:
        if n_ not in names: names.append(n_)
    for n_ in names: me.materials.append(mat(n_))
    me.polygons.foreach_set('material_index', [names.index(n_) for n_ in kmb.m]); me.polygons.foreach_set('use_smooth', kmb.s)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.set_sharp_from_angle(angle=math.radians(40.0)); old = kn.data; kn.data = me
    if old.users == 0: bpy.data.meshes.remove(old)
    R_['knob'] = len(me.vertices)
# ------------------------------------------------------------------------------------------------ gear
if 'gear' in DO:
    g = {'__name__': '__gp7__', 'ARGS': {'scr': SCR}}
    exec(compile(open(os.path.join(TOOLS, '_gp7_build.py'), encoding='utf-8').read(), '_gp7_build.py', 'exec'), g)
    R_['gear'] = g.get('RESULT')
# ------------------------------------------------------------------------------------------------ gscncl
if 'gscncl' in DO:
    R_['gscncl'] = {}
    for nm in ('GS_GSCNCL_L', 'GS_GSCNCL_R'):
        o = bpy.data.objects[nm]; me = own(o)
        pi = {i for i, m_ in enumerate(me.materials) if m_ and m_.name == 'M_FGP_Paint'}
        fs = [p for p in me.polygons if p.material_index in pi and p.center.y*1000 > 10.5 and abs(p.center.z*1000-0.63) < 0.01]
        vi = {i for p in fs for i in p.vertices}
        ys = [me.vertices[i].co.y*1000 for i in vi]; yc = (min(ys)+max(ys))/2
        for i in vi:
            v = me.vertices[i].co; x, y = v.x*1000, v.y*1000
            x2 = math.copysign(abs(x)-0.6, x); y2 = yc+math.copysign(abs(y-yc)-0.6, y-yc)
            v.x, v.y = x2/1000, y2/1000
        me.update()
        xs = [me.vertices[i].co.x*1000 for i in vi]; ys = [me.vertices[i].co.y*1000 for i in vi]
        R_['gscncl'][nm] = dict(faces=len(fs), verts=len(vi), x=[round(min(xs), 2), round(max(xs), 2)], y=[round(min(ys), 2), round(max(ys), 2)])
# ------------------------------------------------------------------------------------------------ lc60
if 'lc60' in DO:
    R_['lc60'] = {}
    for s in 'LR':
        for b in ('RESET', 'MODE', 'STARTSTOP'):
            o = bpy.data.objects['GS_Chrono_%s_%s' % (s, b)]; me = own(o)
            pi = {i for i, m_ in enumerate(me.materials) if m_ and m_.name == 'M_LC60_Paint'}
            other = {i for p in me.polygons if p.material_index not in pi for i in p.vertices}
            vi = {i for p in me.polygons if p.material_index in pi for i in p.vertices} - other
            cx = sum(me.vertices[i].co.x for i in vi)/len(vi); cy = sum(me.vertices[i].co.y for i in vi)/len(vi)
            for i in vi:
                v = me.vertices[i].co; v.x = cx+(v.x-cx)*1.44; v.y = cy+(v.y-cy)*1.44
            me.update()
            xs = [me.vertices[i].co.x*1000 for i in vi]; ys = [me.vertices[i].co.y*1000 for i in vi]
            R_['lc60'][o.name] = [round(max(xs)-min(xs), 2), round(max(ys)-min(ys), 2)]
# ------------------------------------------------------------------------------------------------ cdh
if 'cdh' in DO:
    o = bpy.data.objects['CKPT_CDH']; me = own(o)
    li = {i for i, m_ in enumerate(me.materials) if m_ and m_.name == 'M_CDH_Leg'}
    fs = [p for p in me.polygons if p.material_index in li and -3.0 < p.center.x*1000 < 9.0 and -28.5 < p.center.y*1000 < -24.0]
    # connected components (shared vertices)
    par = {}
    def fnd(a):
        while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
        return a
    for p in fs:
        vs = list(p.vertices)
        for v in vs[1:]: par[fnd(v)] = fnd(vs[0])
    comp = {}
    for p in fs:
        comp.setdefault(fnd(p.vertices[0]), set()).update(p.vertices)
    cb = []
    for k, vs in comp.items():
        xs = [me.vertices[i].co.x*1000 for i in vs]; ys = [me.vertices[i].co.y*1000 for i in vs]
        cb.append((max(xs), min(xs), min(ys), max(ys), vs))
    cb.sort(key=lambda c: -c[0])
    line = cb[0]; text = cb[1:]
    R_['cdh_line'] = [round(t, 2) for t in line[:4]]
    R_['cdh_text_before'] = [round(min(c[1] for c in text), 2), round(max(c[0] for c in text), 2)]
    for c in text:
        for i in c[4]: me.vertices[i].co.x -= 0.0010
    me.update()
    R_['cdh_text_after'] = [round(min(c[1] for c in text)-1.0, 2), round(max(c[0] for c in text)-1.0, 2)]
    R_['cdh_components'] = len(cb)
# ------------------------------------------------------------------------------------------------ cords (shared by mic / airflow)
def cord_ends(o):
    mw = o.matrix_world; V = [mw @ v.co for v in o.data.vertices]
    zt = max(v.z for v in V); top = [v for v in V if v.z > zt-0.010]; Tp = sum(top, Vector())/len(top)
    far = max(V, key=lambda v: (v-Tp).length); bot = [v for v in V if (v-far).length < 0.010]; Jp = sum(bot, Vector())/len(bot)
    return Jp, Tp
def cord_deform(o, dJ, dT):
    me = own(o); mw = o.matrix_world; mi = mw.inverted_safe(); Jp, Tp = cord_ends(o); ax = Tp-Jp; L2 = ax.length_squared
    for v in me.vertices:
        p = mw @ v.co; t = max(0.0, min(1.0, (p-Jp).dot(ax)/L2)); v.co = mi @ (p+dJ*(1-t)+dT*t)
    me.update(); return [round(c, 4) for c in Jp], [round(c, 4) for c in Tp]
D_MIC = {'L': Vector((0.0, 0.0, -0.044)), 'R': Vector((0.002, 0.0, -0.044))} if 'mic' in DO else {'L': Vector(), 'R': Vector()}   # R: +2 mm inboard (lining not exactly mirrored)
D_JACK = Vector((0.0, -0.105, 0.0)) if 'airflow' in DO else Vector()
if 'mic' in DO or 'airflow' in DO:
    R_['cord'] = {}
    for s in 'LR':
        R_['cord'][s] = cord_deform(bpy.data.objects['CKPT_MicCord_'+s], D_JACK, D_MIC[s])
# ------------------------------------------------------------------------------------------------ mic
if 'mic' in DO:
    dg = bpy.context.evaluated_depsgraph_get()
    def tree(o):
        oe = o.evaluated_get(dg); m_ = oe.to_mesh()
        t = BVHTree.FromPolygons([tuple(o.matrix_world @ v.co) for v in m_.vertices], [list(p.vertices) for p in m_.polygons], all_triangles=False)
        oe.to_mesh_clear(); return t
    R_['mic'] = {}
    for s in 'LR':
        for nm in ('CKPT_HandMic_'+s, 'CKPT_MicHolder_'+s):
            o = bpy.data.objects[nm]; o.location = o.location+D_MIC[s]
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        obs = ['CKPT_WFAPost_'+s, 'CKPT_WFSideWin_'+s, 'CKPT_Liner', 'CKPT_WFWindshield_'+s, 'CKPT_WFSideWinSeal_'+s, 'FUS_WinRetainer_'+s, 'GLASS_Cockpit']
        TO = {n: tree(bpy.data.objects[n]) for n in obs if bpy.data.objects.get(n)}
        ov = {}
        for nm in ('CKPT_HandMic_'+s, 'CKPT_MicHolder_'+s):
            t = tree(bpy.data.objects[nm])
            for n, tt in TO.items():
                k = len(t.overlap(tt))
                if k: ov[nm[5:]+'|'+n[5:]] = k
        R_['mic'][s] = ov or 'clear'
# ------------------------------------------------------------------------------------------------ airflow
if 'airflow' in DO:
    R_['airflow'] = {}
    for s in 'LR':
        o = bpy.data.objects['CKPT_WingLower_'+s]; me = own(o); mw = o.matrix_world
        n = 0
        for v in me.vertices:
            if (mw @ v.co).y > 3.22: v.co.y -= 0.105; n += 1
        me.update()
        ys = [(mw @ v.co).y for v in me.vertices]
        rb = bpy.data.objects.get('CKPT_AirflowRecess_'+s)
        if rb: rb.hide_render = True; rb.hide_set(True); rb['retired'] = 'v0.90: AIRFLOW / mic face back in the panel wing (the author 2026-10-20)'
        R_['airflow'][s] = dict(moved=n, y=[round(min(ys), 4), round(max(ys), 4)], box_retired=bool(rb))
        o['detail'] = str(o.get('detail', ''))[:300]+' | v0.90: face back in the panel wing (sidewall v3 DY undone, recess box retired)'
# ------------------------------------------------------------------------------------------------ soffit
if 'soffit' in DO:
    o = bpy.data.objects['CKPT_GS_Soffit']; me = own(o); mw = o.matrix_world; mi = mw.inverted()
    n = 0; xs = []
    for v in me.vertices:
        p = mw @ v.co
        if abs(p.y-py_panel(p.z)) < 0.0015:
            p2 = p+Vector((0.0, -0.004, 0.0)); v.co = mi @ p2; n += 1; xs.append(p.x)
    me.update()
    R_['soffit_front_moved'] = dict(n=n, x=[round(min(xs), 3), round(max(xs), 3)] if xs else None)
    for mn, r in (('M_CkGlare', 0.7), ('M_GS_Under', 0.8), ('M_GS_Label', 0.75)):
        m_ = bpy.data.materials.get(mn)
        if m_: R_.setdefault('rough', {})[mn] = (round(m_.roughness, 2), r); m_.roughness = r
# ------------------------------------------------------------------------------------------------ fgp
if 'fgp' in DO:
    o = bpy.data.objects['GS_FGP']; N = Vector((0.0, 0.966, 0.26)).normalized()
    assert o.parent is None
    o.location = o.location-N*0.0046
    R_['fgp'] = [round(c, 4) for c in o.location]
# ------------------------------------------------------------------------------------------------ reveal
if 'reveal' in DO:
    # windshield-bottom reveal band (glass edge -> lining, under the glareshield): its last lower vertex (BL ~0.49, z 2.816) stood 28 mm
    # in front of the panel face, right over the PFD's top band - the grey sliver that made the PFD look clipped / 'a different shape'
    R_['reveal'] = {}
    for s in 'LR':
        o = bpy.data.objects['CKPT_Reveal_Windshield_'+s]; me = own(o); mw = o.matrix_world; mi = mw.inverted(); n = 0
        for v in me.vertices:
            p = mw @ v.co
            if p.z < 2.84 and p.y > py_panel(p.z)-0.004:
                p.y = py_panel(p.z)-0.004; v.co = mi @ p; n += 1
        me.update(); R_['reveal'][s] = n
R_['ok'] = True
RESULT = R_
