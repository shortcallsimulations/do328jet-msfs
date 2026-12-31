# FGP v7 review build / apply: rebuild the GP-300 guidance panel in place on the live frame of GS_FGP with fgp_v7.py.
# exec'd with ARGS (dict): fgp_src (path of fgp_v7.py).  Sets RESULT.  Does not save.
import bpy, bmesh, math, json, time
from mathutils import Vector, Matrix, Quaternion
_t0 = time.time()
SCR = r"C:\dev\do328jet\blender"
FGP7_SRC = ARGS.get('fgp_src', SCR + r"\tools\ck\fgp7\fgp_v7.py")
for _f in ('eng_lib.py', 'ctl_lib.py', 'legend_lib.py'):
    exec(open(SCR + '\\' + _f, encoding='utf-8').read())
_src = open(SCR + r"\build_glare.py", encoding='utf-8').read()
def _seg(a, b):
    i = _src.index(a); j = _src.index(b, i); return _src[i:j]
exec(_seg("PALETTE.update({", "# v5: small flat artwork helpers"))
exec(_seg("def ring_vfm(", "scn = bpy.context.scene"))
exec(_seg("def link_part(", "made = []"))
made = []
exec(_seg("class Part:", "# ---- switch-light"))
def _kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
C_GS = bpy.data.collections['INT_Glareshield']
_fg = bpy.data.objects['GS_FGP']; WF = _fg.matrix_world.copy()
_old = sorted(o.name for o in bpy.data.objects if o.name == 'GS_FGP' or o.name.startswith('GS_FGP_'))
_props = {n: {k: bpy.data.objects[n][k] for k in ('reg_dz', 'cr_dz') if k in bpy.data.objects[n].keys()} for n in _old}
_nodes_old = sorted(n for n in _old if bpy.data.objects[n].get('msfs_node'))
_clips_old = {n: (bpy.data.objects[n].get('anim_clip'), bpy.data.objects[n].get('anim_kind')) for n in _nodes_old}
_par_old = {n: (bpy.data.objects[n].parent.name if bpy.data.objects[n].parent else None) for n in _old}
for n in sorted(_old, key=lambda n: -n.count('_')): _kill(n)
exec(open(FGP7_SRC, encoding='utf-8').read())
_new = sorted(o.name for o in bpy.data.objects if o.name == 'GS_FGP' or o.name.startswith('GS_FGP_'))
_dflt = _props.get('GS_FGP', {})
for n in _new:
    o = bpy.data.objects[n]
    for k, v in (_props.get(n) or _dflt).items(): o[k] = v
_nodes_new = sorted(n for n in _new if bpy.data.objects[n].get('msfs_node'))
_clips_new = {n: (bpy.data.objects[n].get('anim_clip'), bpy.data.objects[n].get('anim_kind')) for n in _nodes_new}
_par_new = {n: (bpy.data.objects[n].parent.name if bpy.data.objects[n].parent else None) for n in _new}
# checks: plate overhang of every part (local x/y extents vs its plate), arrows / buttons inside the plates
_Mi = bpy.data.objects['GS_FGP'].matrix_world.inverted()
_plates = FGP7['PLATES']; _hy = FGP7['H2']-FGP7['FRAME']
_over = []
for n in _new:
    o = bpy.data.objects[n]
    if n == 'GS_FGP' or o.type != 'MESH' or 'WHEEL' in n: continue
    M_ = _Mi @ o.matrix_world
    xs = []; ys = []
    for v in o.data.vertices:
        p = M_ @ v.co; xs.append(p.x*1000); ys.append(p.y*1000)
    if not xs: continue
    pl = [p for p in _plates if p[0]-0.5 <= (min(xs)+max(xs))/2 <= p[1]+0.5]
    if not pl: _over.append([n, 'no plate']); continue
    x0, x1 = pl[0]
    if min(xs) < x0-0.01 or max(xs) > x1+0.01 or min(ys) < -_hy-0.01 or max(ys) > _hy+0.01:
        _over.append([n, round(min(xs), 2), round(max(xs), 2), round(min(ys), 2), round(max(ys), 2)])
RESULT = {"old": len(_old), "new": len(_new), "names_same": _old == _new, "only_old": sorted(set(_old)-set(_new)), "only_new": sorted(set(_new)-set(_old)),
          "nodes_same": _nodes_old == _nodes_new, "clips_same": _clips_old == _clips_new, "parents_same": _par_old == _par_new,
          "parent_diff": {n: [_par_old.get(n), _par_new.get(n)] for n in _new if _par_old.get(n) != _par_new.get(n)},
          "overhang": _over, "verts_body": len(bpy.data.objects['GS_FGP'].data.vertices), "t": round(time.time()-_t0, 2)}
