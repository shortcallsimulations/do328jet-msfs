# DO328JET - baggage compartment volume variants (v0.42 note for the author: is the lavatory step the reason the hold is 12 % short?)
import bpy, bmesh, math, json
fb = bpy.data.objects['FUS_Body']
tmp_me = fb.data.copy(); tmp = bpy.data.objects.new("_tmpV", tmp_me); bpy.context.scene.collection.objects.link(tmp)
mm = tmp.modifiers.new("M", 'MIRROR'); mm.use_axis[0] = True; mm.use_mirror_merge = True
bpy.context.view_layer.update(); FM = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
bpy.data.objects.remove(tmp); bpy.data.meshes.remove(tmp_me)
DY = 0.02; SEC = {}
ys = [15.30+DY*(k+0.5) for k in range(int((18.0-15.30)/DY))]
for y in ys:
    bm = bmesh.new(); bm.from_mesh(FM)
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, y, 0), plane_no=(0, 1, 0))
    P = [v.co.copy() for v in r['geom_cut'] if isinstance(v, bmesh.types.BMVert)]; bm.free()
    zt = max(p.z for p in P); zb = min(p.z for p in P); zc = 0.5*(zt+zb)
    SEC[round(y, 4)] = (zc, sorted((math.atan2(p.x, p.z-zc), math.hypot(p.x, p.z-zc)) for p in P))
bpy.data.meshes.remove(FM)
def clip(P, f):
    out = []
    for i in range(len(P)):
        a = P[i-1]; b = P[i]; fa = f(a); fb_ = f(b)
        if fb_ >= 0:
            if fa < 0: t = fa/(fa-fb_); out.append((a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])))
            out.append(b)
        elif fa >= 0: t = fa/(fa-fb_); out.append((a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])))
    return out
def area(y, inset, zf, side):
    zc, A = SEC[round(y, 4)]
    Q = [((r_-inset)*math.sin(a), zc+(r_-inset)*math.cos(a)) for a, r_ in A]
    Q = clip(Q, lambda p: p[1]-zf); Q = clip(Q, lambda p: side*(p[0]+0.02))
    if len(Q) < 3: return 0.0
    return 0.5*abs(sum(Q[i][0]*Q[(i+1) % len(Q)][1]-Q[(i+1) % len(Q)][0]*Q[i][1] for i in range(len(Q))))
def vol(y0L, y0R, y1, inset, zlo, zhi, yriser):
    V = 0.0
    for y in ys:
        if y > y1: break
        zf = zlo if y < yriser else zhi
        if y >= y0L: V += area(y, inset, zf, +1)*DY
        if y >= y0R: V += area(y, inset, zf, -1)*DY
    return round(V, 3)
base = dict(y0L=15.347, y0R=15.405, y1=17.855, inset=0.105, zlo=1.895, zhi=2.225, yriser=16.17)
R = {}
R['A_model'] = vol(**base)
b = dict(base); b['y0R'] = 15.347; R['B_no_lav_step'] = vol(**b)
b = dict(base); b['y1'] = 17.9765; R['C_aft_wall_at_FR45'] = vol(**b)
b = dict(base); b['inset'] = 0.022; R['D_lining_at_inner_skin'] = vol(**b)
b = dict(base); b['zhi'] = 1.895; R['E_no_raised_floor'] = vol(**b)
b = dict(base); b.update(y0R=15.347, y1=17.9765, inset=0.022, zhi=1.895); R['F_all_four'] = vol(**b)
result = R
