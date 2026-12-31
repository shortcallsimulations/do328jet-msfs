# DO328JET - NLG pose / animation helper.  exec() it in Blender after build_nlg.py, then:
#   nlg_pose(th, comp=1.0, steer=0.0)  pose every NLG object: th = retraction angle in deg (0 = down & locked,
#                                      98 = up & locked), comp = shock compression (1 = static on the ground,
#                                      0 = fully extended in the air), steer = nose wheel steering deg (+ = left)
#   nlg_bake(name="c_gear", f0=0, f1=100)  keyframes the retraction (frame f0 = gear UP, f1 = gear DOWN - MSFS
#                                      GEAR POSITION 0 = retracted / 1 = extended), strut fully extended throughout.
#                                      Timing (nlg_theta) follows the Dornier gear-swing films LDGret / LDGext: the
#                                      last ~13 deg next to the bay (doors closing / opening) take ~35 % of the swing
#   nlg_pose(0, 1)                     back to the default (static, gear down)
# Uses the custom props written by build_nlg.py: nlg_part / nlg_side / ref_matrix (posed world = delta @ ref).
import bpy, math
from mathutils import Matrix, Vector
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\nlg_geom.py", encoding="utf-8").read())
def _M(l): return Matrix((l[0:4], l[4:8], l[8:12], l[12:16]))
def _depth(o):
    d = 0; p = o.parent
    while p is not None: d += 1; p = p.parent
    return d
def _nlg_objs():
    return sorted([o for o in bpy.data.objects if 'nlg_part' in o.keys()], key=_depth)
def nlg_solve(th, comp=1.0, steer=0.0):
    return solve_marched(th, comp, steer)
def nlg_pose(th, comp=1.0, steer=0.0):
    o = nlg_solve(th, comp, steer)
    for ob in _nlg_objs():
        D = o[ob['nlg_part']]; sc = None
        if isinstance(D, tuple): D, sc = D
        if ob['nlg_side'] == 'R': D = mirror_M(D)
        W = D @ _M(list(ob['ref_matrix']))
        if sc is not None: W = W @ Matrix.Diagonal((1.0, sc, 1.0, 1.0))
        ob.matrix_world = W
    bpy.context.view_layer.update()
    return {k: (round(v, 2) if isinstance(v, float) else None) for k, v in o.items() if isinstance(v, float)}
# gear position p (0 = up, 1 = down) -> leg angle, from the Dornier films (3.5 fps, 328-100 - same NLG layout).
# Extension (34.5 frames): doors open while the leg creeps from 98 to ~85 deg (10.5 frames, wheel still hidden), the
# wheel then drops out quickly (~58 deg 4 frames later) and slows into the down-lock (16 deg at 83 %).  Retraction
# (22 frames): 0->85 deg in 13 frames, 85->98 deg (front doors closing) in 9.  One curve has to serve both
# directions in MSFS, so it follows the extension film with the slow stowed end both films show:
NLG_TIMING = [(0.00, 98.0), (0.14, 94.0), (0.31, 85.0), (0.44, 62.0), (0.62, 40.0), (0.84, 14.0), (1.00, 0.0)]
def nlg_theta(p):
    P = NLG_TIMING; p = min(max(p, 0.0), 1.0)
    xs = [a for a, b in P]; ys = [b for a, b in P]; n = len(P)
    d = [(ys[i+1]-ys[i])/(xs[i+1]-xs[i]) for i in range(n-1)]
    m = [d[0]]+[0.0 if d[i-1]*d[i] <= 0 else 2.0/(1.0/d[i-1]+1.0/d[i]) for i in range(1, n-1)]+[d[-1]]
    m[0] = 0.0; m[-1] = 0.0                                                 # ease in / out at the locks
    k = max(i for i in range(n-1) if xs[i] <= p) if p < 1.0 else n-2
    h = xs[k+1]-xs[k]; t = (p-xs[k])/h
    return ((2*t**3-3*t*t+1)*ys[k]+(t**3-2*t*t+t)*h*m[k]+(-2*t**3+3*t*t)*ys[k+1]+(t**3-t*t)*h*m[k+1])
def nlg_bake(name="c_gear", f0=0, f1=100, step=2):
    obs = _nlg_objs()
    for ob in obs:
        ob.rotation_mode = 'QUATERNION'
        if ob.animation_data and ob.animation_data.action: ob.animation_data.action = None
    for f in range(f0, f1+1, step):
        th = nlg_theta((f-f0)/(f1-f0))
        nlg_pose(th, comp=0.0)
        for ob in obs:
            for path in ('location', 'rotation_quaternion', 'scale'): ob.keyframe_insert(path, frame=f)
    for ob in obs:
        if ob.animation_data and ob.animation_data.action:
            ob.animation_data.action.name = f"{name}_{ob.name}"
    nlg_pose(0.0, 1.0)
    return len(obs)
