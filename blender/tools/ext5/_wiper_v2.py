# DO328JET - windshield wiper v2 (2026-10-21; the author: "Yes please go for the wiper reshape. Going for highest detail possible.")
# Geometry from the photos, fitted jointly (ext5/wfit.py: 'more nose shape' 3102 + 'nose shape' with the wipers stopped at the top of the
# stroke, DAC head-on 'p11' parked; each through its solved camera, back-projected into the wiper frame) plus the hub seen in 8 photos
# (hub rays triangulate the shaft ~6 cm higher up the sill than the v1 origin). Joint fit with that shaft: sweep 79 deg, knuckle near the sill,
# blade ~0.49 m in the photos - modelled 0.43 m so the parked outer end stays inside the outboard retainer (the real blade is lifted over it by
# the parking ramp, which a single-axis clip cannot do), blade-arm attachment at the blade middle.
# TMJ / FCOM Ice & Rain: arm with a ROLLER that runs onto a ramp to lift the parked blade; blade = rigid neoprene in a light-metal strip,
# attached with a screw and lock nut; parked near the horizontal. Photos: cast arm head on the shaft, tapered black channel arm stood
# off the nose skin, bright knuckle / roller at the sill, flat extension strap running beside the blade (hub side) to the clamp block.
# Frame: FUS_Wiper_<s> local (origin on the shaft, X along the parked blade, Y up the glass, Z = windshield normal); built for L,
# mirrored in Y (faces reversed) for R.  Heights from the surface maps (_wiper_env.py): glass z -0.059 (highest -0.0582 under the sweep),
# sill / outboard retainer -0.045, skin at the old origin 0.062 (slope dz/dy -0.42). Clearance checked over the whole 0..79 deg sweep.
# R3: squeegee lip raised to -0.0577 (>= 0.5 mm over the glass everywhere), blade outer end 0.612 (was 0.631: strip / end cap touched the
#     outboard retainer at park).
import bpy, bmesh, math, json
from mathutils import Vector, Matrix
TAG = 'WIPER_V2_R3'
SHAFT = (0.029, 0.056)    # R2: new shaft in the OLD wiper frame (photo hub rays from 8 views meet at (0.014, 0.062); joint fit with the
                          # park + stop poses (0.029, 0.056)) - the old origin sat ~6 cm too far below the sill
SWEEP = 79.0              # R2: joint fit 79.1 deg (soft-L1 81.0); with the old shaft the same photos fitted 71.5
P = dict(   # all in the NEW frame (origin on the new shaft, axes unchanged)
    head_r=0.016, head_z0=0.026, head_z1=0.058, base_r=0.020, base_z1=0.042, nut_r=0.0085, nut_z1=0.065,
    K=(0.117, 0.178), arm_z0=0.052, arm_zK=-0.028, arm_w0=0.013, arm_wK=0.009, arm_h=0.012, arm_t=0.0016,
    knuckle_r=0.0068, knuckle_w=0.024, roller_r=0.0080, roller_w=0.006, roller_off=0.017, roller_z=-0.031,
    B_in=(0.183, 0.204), B_out=(0.612, 0.2251), glass_z=-0.0590,
    rub=[(-0.00075, -0.0577), (-0.0020, -0.0522), (-0.0040, -0.0495), (0.0040, -0.0495), (0.0020, -0.0522), (0.00075, -0.0577)],
    strip_w=0.0110, strip_z0=-0.0497, strip_z1=-0.0455,
    block_L=0.044, block_w=0.016, block_z0=-0.0460, block_z1=-0.0355,
    strap_w=0.008, strap_t=0.003, strap_off=0.016, strap_z=-0.0365, strap_t0=0.10,
)
def mat(name, rgba, metal, rough):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name); m.diffuse_color = rgba; m.metallic = metal; m.roughness = rough
    return m
# ------------------------------------------------------------------ mesh helpers (bmesh, local frame)
class B:
    def __init__(self): self.bm = bmesh.new(); self.mi = []
    def face(self, vs, m):
        f = self.bm.faces.new(vs); f.material_index = m; return f
    def loop_strip(self, rings, m, close=True, caps=True):
        """rings: list of equal-length vertex lists (each a closed loop); faces between consecutive rings, optional caps"""
        bm = self.bm; R = [[bm.verts.new(p) for p in ring] for ring in rings]; n = len(R[0])
        for a, b in zip(R[:-1], R[1:]):
            for i in range(n if close else n-1):
                j = (i+1) % n; self.face([a[i], a[j], b[j], b[i]], m)
        if caps:
            for ring, rev in ((R[0], True), (R[-1], False)):
                f = self.face(ring[::-1] if rev else ring, m)
                bmesh.ops.triangulate(bm, faces=[f], quad_method='BEAUTY', ngon_method='BEAUTY')
        return R
    def cyl(self, c, axis, r, h, n, m, r1=None, cap0=True, cap1=True):
        axis = Vector(axis).normalized(); a = axis.orthogonal().normalized(); b = axis.cross(a)
        r1 = r if r1 is None else r1
        ring = lambda o, rr: [Vector(c)+axis*o+(a*math.cos(2*math.pi*k/n)+b*math.sin(2*math.pi*k/n))*rr for k in range(n)]
        return self.loop_strip([ring(-h/2, r), ring(h/2, r1)], m, caps=True)
def frame(t):
    t = Vector(t).normalized(); lat = Vector((-t.y, t.x, 0.0)).normalized(); up = t.cross(lat).normalized()
    if up.z < 0: up = -up; lat = -lat
    return lat, up
def sweep(Bm, pts, prof, m, scale=None):
    """extrude a closed 2-D profile (a = lateral, b = up) along a polyline of 3-D points"""
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)])
        lat, up = frame(t); s = scale[i] if scale else 1.0
        rings.append([Vector(p)+lat*(a*s)+up*b for a, b in prof])
    return Bm.loop_strip(rings, m)
def rrect(w, h, r, n=3):
    """rounded rectangle profile centred on (0, h/2): w wide, h tall"""
    pts = []
    for cx, cy, a0 in ((w/2-r, h-r, 0), (-w/2+r, h-r, 90), (-w/2+r, r, 180), (w/2-r, r, 270)):
        for k in range(n+1):
            a = math.radians(a0+90*k/n); pts.append((cx+r*math.cos(a), cy+r*math.sin(a)))
    return pts
# ------------------------------------------------------------------ the wiper
def build_left(p=P):
    Bm = B(); bm = Bm.bm
    M_ARM, M_RUB, M_STRIP, M_MET = 0, 1, 2, 3
    O = Vector((0, 0, 0)); Z = Vector((0, 0, 1))
    K = Vector((p['K'][0], p['K'][1], 0)); Kd = Vector((K.x, K.y, 0)).normalized(); lat = Vector((-Kd.y, Kd.x, 0))
    # 1. arm head on the shaft: base frustum (into the skin), cylinder, hex nut + dome cap
    Bm.cyl((0, 0, (p['head_z0']+p['base_z1'])/2), Z, p['base_r'], p['base_z1']-p['head_z0'], 28, M_ARM, r1=p['head_r'])
    Bm.cyl((0, 0, (p['base_z1']+p['head_z1'])/2), Z, p['head_r'], p['head_z1']-p['base_z1'], 28, M_ARM, r1=p['head_r']*0.94)
    Bm.cyl((0, 0, p['head_z1']+0.0035), Z, p['nut_r'], 0.007, 6, M_MET)
    Bm.cyl((0, 0, p['head_z1']+0.0080), Z, p['nut_r']*0.75, 0.0025, 16, M_MET, r1=p['nut_r']*0.3)
    # 2. main arm: U-channel (open underneath), tapered, straight from the head to the knuckle
    w0, wK, h, t = p['arm_w0'], p['arm_wK'], p['arm_h'], p['arm_t']
    prof = [(-1.0, 0.0), (-1.0, h-0.003), (-0.80, h-0.0004), (-0.55, h), (0.55, h), (0.80, h-0.0004), (1.0, h-0.003), (1.0, 0.0),
            (1.0-t/w0*1.6, 0.0), (1.0-t/w0*1.6, h-t-0.002), (0.5, h-t), (-0.5, h-t), (-1.0+t/w0*1.6, h-t-0.002), (-1.0+t/w0*1.6, 0.0)]
    N = 14; pts = []; sc = []
    for i in range(N+1):
        s = i/N; q = O.lerp(K, s); q.z = p['arm_z0']+(p['arm_zK']-p['arm_z0'])*s - h/2
        pts.append(q - Kd*0.012*(1-s) if i == 0 else q); sc.append(w0+(wK-w0)*s)
    prof_n = [(a, b) for a, b in prof]
    rings = []
    for i, q in enumerate(pts):
        tt = (pts[min(i+1, N)]-pts[max(i-1, 0)]); la, up = frame(tt)
        rings.append([q+la*(a*sc[i])+up*b for a, b in prof_n])
    Bm.loop_strip(rings, M_ARM)
    # 3. knuckle (hinge) across the arm + pin heads, roller on the outer side (runs onto the parking ramp)
    Kc = Vector((K.x, K.y, p['arm_zK']))
    Bm.cyl(Kc, lat, p['knuckle_r'], p['knuckle_w'], 18, M_ARM)
    for sgn in (-1, 1): Bm.cyl(Kc+lat*sgn*(p['knuckle_w']/2+0.0012), lat, p['knuckle_r']*0.55, 0.0024, 12, M_MET)
    Rc = Vector((K.x, K.y, p['roller_z'])) - lat*p['roller_off']
    Bm.cyl(Rc, lat, p['roller_r'], p['roller_w'], 20, M_MET)
    Bm.cyl(Rc + lat*(p['roller_w']/2+0.004), lat, 0.0028, 0.008, 10, M_MET)                     # axle into the knuckle
    # 4. blade: light-metal strip + neoprene squeegee + end caps, clamp block with screw / lock nut at the middle
    Bi = Vector((p['B_in'][0], p['B_in'][1], 0)); Bo = Vector((p['B_out'][0], p['B_out'][1], 0)); ub = (Bo-Bi).normalized()
    nb = Vector((ub.y, -ub.x, 0))                                                    # in-plane normal toward the hub side
    NB = 24
    line = [Bi.lerp(Bo, k/NB) for k in range(NB+1)]
    sweep(Bm, line, p['rub'], M_RUB)
    sp = [(a, p['strip_z0']+b) for a, b in rrect(p['strip_w'], p['strip_z1']-p['strip_z0'], 0.0012, 2)]
    sweep(Bm, [Bi+ub*0.006, Bo-ub*0.006], sp, M_STRIP)
    cap = [(a, p['strip_z0']-0.0005+b) for a, b in rrect(p['strip_w']+0.0016, p['strip_z1']-p['strip_z0']+0.0016, 0.0016, 2)]
    for e0, e1 in ((Bi-ub*0.002, Bi+ub*0.014), (Bo-ub*0.014, Bo+ub*0.002)): sweep(Bm, [e0, e1], cap, M_ARM)
    A = Bi.lerp(Bo, 0.5)
    bp = [(a, p['block_z0']+b) for a, b in rrect(p['block_w'], p['block_z1']-p['block_z0'], 0.0025, 2)]
    sweep(Bm, [A-ub*p['block_L']/2, A+ub*p['block_L']/2], bp, M_ARM)
    zs = (p['block_z0']+p['block_z1'])/2
    Bm.cyl(Vector((A.x, A.y, zs))+nb*(p['block_w']/2+0.0012), nb, 0.0040, 0.0024, 6, M_MET)        # screw head (hub side)
    Bm.cyl(Vector((A.x, A.y, zs))-nb*(p['block_w']/2+0.0015), nb, 0.0042, 0.0030, 6, M_MET)        # lock nut
    # 5. extension strap: knuckle -> beside the blade (hub side, strap_off from the blade line) -> clamp block side
    P1 = Bi.lerp(Bo, p['strap_t0'])+nb*p['strap_off']; P2 = A+nb*(p['block_w']/2+0.0040)
    Kz = p['arm_zK']; sz = p['strap_z']
    path = [Vector((K.x, K.y, Kz))+Kd*0.004]
    for k in range(1, 7):                                                                # smooth bend from the knuckle
        s = k/6; q = path[0].lerp(P1, s); q.z = Kz+(sz-Kz)*(3*s*s-2*s*s*s); path.append(q)
    for k in range(1, 9): q = P1.lerp(P2, k/8); q.z = sz; path.append(q)
    stp = [(a, b-p['strap_t']/2) for a, b in rrect(p['strap_w'], p['strap_t'], 0.0008, 1)]
    sweep(Bm, path, stp, M_ARM)
    # clamp lug from the strap end onto the block side
    Bm.cyl(Vector((P2.x, P2.y, sz))-nb*0.0018, nb, 0.0050, 0.0040, 12, M_ARM)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))                         # every part is closed -> outward
    bm.normal_update()
    return bm
def install(args=None):
    """replace the mesh data of FUS_Wiper_L / _R (old meshes kept with a fake user as <name>_v1), keep transforms / props / clips"""
    out = {'tag': TAG}
    mats = [mat('M_WiperBlack', (0.02, 0.02, 0.022, 1), 0.0, 0.45), mat('M_WiperRubber', (0.012, 0.012, 0.012, 1), 0.0, 0.75),
            mat('M_WiperStrip', (0.12, 0.12, 0.13, 1), 0.85, 0.40), mat('M_WiperMetal', (0.62, 0.62, 0.64, 1), 1.0, 0.28)]
    for side, sg in (('L', 1), ('R', -1)):
        o = bpy.data.objects['FUS_Wiper_'+side]
        bm = build_left()
        if sg < 0:
            for v in bm.verts: v.co.y = -v.co.y
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        old = o.data
        if not o.get('wiper_v2_shaft'):
            Mw = o.matrix_world.copy(); sh = Matrix.Translation(Vector((SHAFT[0], sg*SHAFT[1], 0.0)))
            o.matrix_world = Mw @ sh; o['wiper_v2_shaft'] = [SHAFT[0], sg*SHAFT[1], 0.0]
        k = float(SWEEP)
        o['anim_keys'] = (0.0, sg*k/2, sg*k)
        me = bpy.data.meshes.new('FUS_Wiper_'+side+'_v2'); bm.to_mesh(me); bm.free()
        for m in mats: me.materials.append(m)
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
        if not bpy.data.meshes.get(old.name+'_v1'):
            old.name = old.name+'_v1'; old.use_fake_user = True
        o.data = me; me.name = 'FUS_Wiper_'+side
        o['wiper_v2'] = TAG
        o['detail'] = ('Windshield wiper v2 (2026-10-21, photo fit 3102 / nose shape / DAC head-on + TMJ Ice&Rain): cast arm head on the shaft, '
                       'tapered channel arm to a knuckle with the parking-ramp roller, extension strap beside the blade to a clamp block (screw + '
                       'lock nut), 0.43 m light-metal strip with neoprene squeegee. Shaft 6 cm higher than v1 (photo hub rays), sweep 79 deg from the '
                       'parked (near horizontal) position (joint photo fit). '
                       'Shapes / sizes ESTIMATED from photos.')
        out[side] = {'verts': len(me.vertices), 'faces': len(me.polygons), 'tris': sum(len(p.vertices)-2 for p in me.polygons)}
    return out
