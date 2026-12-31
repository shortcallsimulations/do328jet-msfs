# DO328JET - texture plan, phase 1: mesh audit of the PILOT SET (set 1: main panel + glareshield, the author 2026-10-11: 'Before we
# unwrap we'll triple check the mesh to get it exactly where we want it and as detailed as possible').  READ-ONLY.
# Per object in the pilot area (INT_MainPanel, INT_Glareshield + the shell parts listed in SHELL):
#   class   shell (painted structure: the set's main surfaces) | unit (instrument / switch bodies, knobs, buttons) | legend (geometry
#           lettering, placards, ticks - stays geometry) | lit (lit twins) | glass (glass, screens, LCDs) | dial | click
#   hygiene faces, n-gons, tris, zero-area, duplicate faces, loose verts, non-manifold (>2 faces), boundary edges, modifiers, scale,
#           shared mesh data (users > 1)
#   area    world area (m2) and the part of it SEEN from the crew / photo eyes (EYES_R of liner_earcut.py, mirrored): a face counts as
#           seen when, from at least one eye, it faces the eye and the ray to its centre reaches it first (glass, lit twins and click
#           boxes do not occlude).  Faces are sampled (one point per ~2 cm2, up to 16 per triangle), so a large face that is partly
#           hidden counts in part.  Per material too, so lettering faces inside unit objects show separately.
#   shape   n-gons that are not flat (max distance of a vertex from the face plane > 0.2 mm), smooth-shaded faces, custom normals,
#           UV layers
#   images  materials in the pilot area that already use image textures
# Runs on a timer (the call returns at once), writes _pilot_audit.json.  Usage: exec(open(SCR+r'\_pilot_audit.py').read())
import bpy, bmesh, json, math, os, time, traceback
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_pilot_audit.json"
SHELL = ['CKPT_Panel', 'CKPT_PanelWing_L', 'CKPT_PanelWing_R', 'CKPT_PanelWing_L_Fairing', 'CKPT_PanelWing_R_Fairing',
         'CKPT_WingLower_L', 'CKPT_WingLower_R', 'CKPT_Glareshield', 'CKPT_GS_Soffit', 'CKPT_GSEar_L', 'CKPT_GSEar_R']
COLLS = ('INT_MainPanel', 'INT_Glareshield')
EYES_R = [(0.006, 4.546, 2.813), (-0.027, 4.309, 2.889), (0.436, 4.15, 3.115), (-0.436, 4.15, 3.115), (-0.436, 3.94, 3.08),
          (0.0, 4.0, 2.95), (0.436, 3.94, 3.08),
          # head movement round the design eye (TrackIR / VR), leaning back, and the view in from the cockpit door
          (0.586, 4.15, 3.115), (0.286, 4.15, 3.115), (0.436, 4.15, 3.0), (0.436, 4.35, 3.12), (0.0, 4.9, 3.1)]
EYES = []
for e in EYES_R:
    for s in (1, -1):
        p = Vector((s*e[0], e[1], e[2]))
        if all((p-q).length > 1e-4 for q in EYES): EYES.append(p)
GLASSY = ('Glass', 'Glazing', 'Windshield', 'Lit', 'Click', 'Cutter', 'Screen', 'LCD')
def mat_name(o, i):
    try:
        m = o.material_slots[i].material; return m.name if m else '-'
    except IndexError: return '-'
SET2 = ('CKPT_ConsoleFwd_L', 'CKPT_ConsoleFwd_R')                       # in INT_MainPanel, painted with set 2 (consoles)
def klass(n):
    if n in SHELL: return 'shell'
    if n in SET2: return 'set2'
    if '_Click' in n: return 'click'
    if '_Lit' in n or n.endswith('Lit'): return 'lit'
    if any(k in n for k in ('Glass', 'Screen', 'LCD')): return 'glass'
    if n.endswith('_Dial'): return 'dial'
    if n.endswith(('_Leg', '_LegL', '_LegU', '_Ticks')) or 'Placard' in n: return 'legend'
    return 'unit'
LEGEND_MATS = ('Label', 'Txt', '_Leg', 'Tick', 'Placard')
def _run():
    t0 = time.time(); R = {'eyes': [list(map(lambda v: round(v, 3), e)) for e in EYES], 'objects': {}, 'mats': {}, 'images': {},
                           'by_class': {}, 'err': None}
    try:
        names = set(SHELL)
        for cn in COLLS:
            c = bpy.data.collections.get(cn)
            if c: names |= {o.name for o in c.all_objects if o.type == 'MESH'}
        objs = [bpy.data.objects[n] for n in sorted(names) if bpy.data.objects.get(n) and bpy.data.objects[n].type == 'MESH']
        # occluder BVH: every render-visible interior mesh in the cockpit (y > 2.0), minus glass / lit / click faces
        V = []; P = []; OWN = []
        for o in bpy.data.objects:
            if o.type != 'MESH' or o.hide_render or o.name.startswith(('CUT', 'REF_', 'BAKE_', 'BP_', 'PrevCam', 'CmpCam')): continue
            if any(k in o.name for k in ('_Lit', 'Lit_', '_Click', 'Glass', 'Glazing')) or o.name.endswith('Lit'): continue
            col = o.users_collection[0].name if o.users_collection else ''
            if not (col.startswith(('INT_', 'OH_')) or o.name.startswith(('CKPT', 'GS_'))): continue
            M = o.matrix_world
            bb = [M @ Vector(c) for c in o.bound_box]
            if max(b.y for b in bb) < 2.0: continue
            me = o.data; base = len(V); V.extend(M @ v.co for v in me.vertices)
            for p in me.polygons:
                mn = mat_name(o, p.material_index)
                if any(k in mn for k in GLASSY): continue
                P.append([base+i for i in p.vertices]); OWN.append(o.name)
        bvh = BVHTree.FromPolygons(V, P, epsilon=0.0); R['bvh_faces'] = len(P)
        agg = {}
        for o in objs:
            me = o.data; M = o.matrix_world; N3 = M.to_3x3().inverted().transposed(); k = klass(o.name)
            col = o.users_collection[0].name if o.users_collection else '-'
            bm = bmesh.new(); bm.from_mesh(me); seen = set(); dup = 0
            for f in bm.faces:
                key = tuple(sorted((round(v.co.x, 5), round(v.co.y, 5), round(v.co.z, 5)) for v in f.verts))
                if key in seen: dup += 1
                else: seen.add(key)
            nm = sum(1 for e in bm.edges if len(e.link_faces) > 2); bd = sum(1 for e in bm.edges if e.is_boundary)
            loose = sum(1 for v in bm.verts if not v.link_edges); bm.free()
            ng = sum(1 for p in me.polygons if len(p.vertices) > 4); tri = sum(1 for p in me.polygons if len(p.vertices) == 3)
            area = vis = 0.0; zero = 0; mats = {}; warp = 0; smooth = 0
            do_vis = k in ('shell', 'unit', 'legend', 'dial', 'set2')
            for p in me.polygons:
                vs = [M @ me.vertices[i].co for i in p.vertices]
                tris = [(vs[0], vs[j], vs[j+1]) for j in range(1, len(vs)-1)]
                ta = [((b-a0).cross(c-a0)).length/2 for a0, b, c in tris]; a = sum(ta)
                if a < 1e-9: zero += 1; continue
                smooth += int(p.use_smooth)
                n = (N3 @ p.normal).normalized()
                if len(vs) > 4:
                    c0 = M @ p.center
                    if max(abs((v-c0).dot(n)) for v in vs) > 0.0002: warp += 1
                area += a; mn = mat_name(o, p.material_index); m = mats.setdefault(mn, [0.0, 0.0])
                m[0] += a; sv = 0.0
                if do_vis:
                    for (A, B, C), at in zip(tris, ta):
                        ns = max(1, min(16, int(round(at/2e-4)))); hit = 0
                        for q in range(ns):
                            r1 = (q+0.5)/ns; r2 = (q*0.618034+0.31) % 1.0; s1 = math.sqrt(r1)
                            pt = A*(1-s1)+B*(s1*(1-r2))+C*(s1*r2)
                            for e in EYES:
                                d = pt-e; L = d.length
                                if L < 1e-6 or n.dot(d) >= 0: continue
                                h = bvh.ray_cast(e, d/L, L+0.002)
                                if h[0] is None or h[3] >= L-0.0015: hit += 1; break
                        sv += at*hit/ns
                vis += sv; m[1] += sv
            sc = o.scale
            R['objects'][o.name] = {'class': k, 'coll': col, 'faces': len(me.polygons), 'ngons': ng, 'tris': tri, 'zero': zero,
                                    'dup': dup, 'loose': loose, 'nonmanifold': nm, 'boundary': bd,
                                    'mods': sorted({md.type for md in o.modifiers}),
                                    'scale': int(max(abs(sc.x-1), abs(sc.y-1), abs(sc.z-1)) > 1e-4), 'users': me.users,
                                    'mesh': me.name, 'parent': o.parent.name if o.parent else '', 'warped_ngons': warp,
                                    'smooth': smooth, 'custom_normals': int(me.has_custom_normals), 'uv': len(me.uv_layers),
                                    'area_cm2': round(area*1e4, 1), 'seen_cm2': round(vis*1e4, 1),
                                    'mats': {mn: [round(v[0]*1e4, 1), round(v[1]*1e4, 1)] for mn, v in mats.items()}}
            a = agg.setdefault(k, {'objs': 0, 'faces': 0, 'ngons': 0, 'warped_ngons': 0, 'zero': 0, 'dup': 0, 'loose': 0,
                                   'nonmanifold': 0, 'area_cm2': 0.0, 'seen_cm2': 0.0, 'shared_mesh': 0, 'with_uv': 0})
            for kk, vv in (('objs', 1), ('faces', len(me.polygons)), ('ngons', ng), ('warped_ngons', warp), ('with_uv', int(len(me.uv_layers) > 0)),
                           ('zero', zero), ('dup', dup), ('loose', loose),
                           ('nonmanifold', nm), ('area_cm2', area*1e4), ('seen_cm2', vis*1e4), ('shared_mesh', int(me.users > 1))):
                a[kk] += vv
            for mn, v in mats.items():
                t = R['mats'].setdefault(mn, {'area_cm2': 0.0, 'seen_cm2': 0.0, 'classes': [], 'legend': any(s in mn for s in LEGEND_MATS)})
                t['area_cm2'] += v[0]*1e4; t['seen_cm2'] += v[1]*1e4
                if k not in t['classes']: t['classes'].append(k)
        for k, a in agg.items(): R['by_class'][k] = {kk: (round(vv, 1) if isinstance(vv, float) else vv) for kk, vv in a.items()}
        for mn, t in R['mats'].items():
            t['area_cm2'] = round(t['area_cm2'], 1); t['seen_cm2'] = round(t['seen_cm2'], 1)
            m = bpy.data.materials.get(mn)
            if m and m.use_nodes:
                imgs = [nd.image.name for nd in m.node_tree.nodes if nd.type == 'TEX_IMAGE' and nd.image]
                if imgs: R['images'][mn] = imgs
    except Exception: R['err'] = traceback.format_exc()
    R['t'] = round(time.time()-t0, 1)
    json.dump(R, open(OUT, 'w'))
    return None
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.3)
