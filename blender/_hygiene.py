# DO328JET - mesh hygiene clean-up (texture plan, phase 1).  Idempotent post-build step for the objects about to be unwrapped:
#   1. zero-area faces  -> deleted (faces only; no vertex is merged or moved - a first try with dissolve_degenerate moved lettering
#                          vertices by up to 0.7 mm).  Slivers with a tiny but real area are kept.
#   2. duplicate faces  -> faces on the same vertex positions (shared or coincident vertices) facing the SAME way: the copy is deleted
#                          (they z-fight).  Facing the OPPOSITE way is a two-sided pair (both sides drawn): reported, never deleted
#   3. loose vertices   -> deleted
# MODE 'dry' (default) works on a copy and writes the report only; MODE 'apply' writes the cleaned mesh back.  Either way the report
# lists, per object, counts before / after, the world area before / after (cm2) and the largest move of any kept vertex (mm, must be 0).
# OBJECTS = list of names (default: the pilot set from _pilot_audit.json classes shell / unit / legend / dial).  Writes _hygiene.json.
import bpy, bmesh, json, os, time, traceback
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_hygiene.json"
MODE = globals().get('MODE', 'dry'); DEG = 1e-6
def _area(bm, M):
    a = 0.0
    for f in bm.faces:
        vs = [M @ v.co for v in f.verts]
        a += sum(((vs[j]-vs[0]).cross(vs[j+1]-vs[0])).length/2 for j in range(1, len(vs)-1))
    return a
def _zero(bm): return [f for f in bm.faces if f.calc_area() < 1e-12]
def clean(o):
    me = o.data; M = o.matrix_world; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    before = {'verts': len(bm.verts), 'faces': len(bm.faces), 'zero': len(_zero(bm)),
              'loose': sum(1 for v in bm.verts if not v.link_edges)}
    a0 = _area(bm, M); orig = {v.index: v.co.copy() for v in bm.verts}
    lay = bm.verts.layers.int.new('_oid')
    for v in bm.verts: v[lay] = v.index
    z = _zero(bm)
    if z: bmesh.ops.delete(bm, geom=z, context='FACES_ONLY')
    seen = {}; dups = []; twosided = 0
    for f in bm.faces:
        key = frozenset((round(v.co.x, 6), round(v.co.y, 6), round(v.co.z, 6)) for v in f.verts)
        if len(key) < len(f.verts): continue
        if key in seen:
            if f.normal.dot(seen[key].normal) > 0: dups.append(f)
            else: twosided += 1
        else: seen[key] = f
    if dups: bmesh.ops.delete(bm, geom=dups, context='FACES_ONLY')
    loose = [v for v in bm.verts if not v.link_edges]
    if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
    moved = max(((M @ v.co)-(M @ orig[v[lay]])).length for v in bm.verts) if bm.verts else 0.0
    after = {'verts': len(bm.verts), 'faces': len(bm.faces), 'zero': len(_zero(bm)),
             'loose': sum(1 for v in bm.verts if not v.link_edges)}
    a1 = _area(bm, M); bm.verts.layers.int.remove(lay)
    rep = {'before': before, 'after': after, 'dup_deleted': len(dups), 'two_sided_pairs': twosided,
           'area_cm2': [round(a0*1e4, 3), round(a1*1e4, 3)], 'max_move_mm': round(moved*1000, 4)}
    changed = before != after or dups
    if MODE == 'apply' and changed:
        if me.users > 1: o.data = me = me.copy()
        bm.to_mesh(me); me.update()
    bm.free(); return rep, bool(changed)
def _run():
    t0 = time.time(); R = {'mode': MODE, 'objects': {}, 'err': None}
    try:
        names = globals().get('OBJECTS')
        if not names:
            A = json.load(open(SCR+r"\_pilot_audit.json"))
            names = [n for n, d in A['objects'].items() if d['class'] in ('shell', 'unit', 'legend', 'dial')]
        for n in sorted(names):
            o = bpy.data.objects.get(n)
            if o is None or o.type != 'MESH': continue
            rep, ch = clean(o)
            if ch or rep['two_sided_pairs']: R['objects'][n] = rep
        R['checked'] = len(names)
    except Exception: R['err'] = traceback.format_exc()
    R['t'] = round(time.time()-t0, 1); json.dump(R, open(OUT, 'w'), indent=1); return None
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.3)
