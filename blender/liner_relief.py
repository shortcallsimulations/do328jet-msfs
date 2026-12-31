# DO328JET - lining relief at the panel / footwell (v0.60, 2026-10-12).  Airframe edit, run ONCE (idempotent), before the cockpit chain.
# Why (the author's v0.59 sim test: 'theres some clipping going on near the panel'): CKPT_Liner is the generic lining 0.070 m inside the
# OUTER skin (build_cockpit, INFERRED) = ~50 mm inside the skin's inner surface.  At the panel the photos show the wall much further out:
# the blue front photo (V. Nesenyuk, camera solved on the DU bezels, rms 1 px) puts the AIRFLOW / mic face's outboard edge at |BL| 0.92
# (STA 3.20, WL 2.49) where the lining stood at 0.89 and the skin's inner surface is at 0.94.  With the panel group fitted to the lining
# where it finally sits (build_mainpanel v3.8) the AIRFLOW face came out 37 mm wide (photo ~150 mm) - too narrow for the slot and the mic
# bay.  So the side-wall lining is moved outboard to GAP inside the skin's inner surface over the panel / footwell zone, faded out
# smoothly towards the floor, the windshield sill and aft to the side window (weights below, all WL registered = final airframe frame).
# The displacement is a smooth field D(side, STA, WL) (ray from |BL| 0.40 outboard: skin inner surface - lining - GAP, times the zone
# weight, box-blurred), applied along +-BL to every lining vertex on that side at that (STA, WL).
# Applied to the lining's SOURCE mesh CKPT_Liner__src (liner_earcut.py restores the object from it; glare_v7 / build_mainpanel and the
# wall builders read it) - the untouched source is kept as mesh CKPT_Liner__src_prerelief (fake user).  MODE='undo' puts it back.
# Writes _liner_relief.json.
import bpy, json, math, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = r"C:\dev\do328jet\blender\_liner_relief.json"
VER = 1
GAP = globals().get('GAP', 0.015)
Y_IN, Y_FULL0, Y_FULL1, Y_OUT = 2.55, 2.70, 3.30, 3.55        # STA: fade in 2.55-2.70, full to 3.30, fade out by 3.55 (side window)
Z_IN, Z_FULL0, Z_FULL1, Z_OUT = 1.95, 2.05, 2.55, 2.75        # WL (registered): floor fade, full to 2.55, fade out by 2.75 (ears / sill)
GY = (2.50, 3.62, 0.02); GZ = (1.90, 2.82, 0.02); BLUR = 2
def ss(t): t = max(0.0, min(1.0, t)); return t*t*(3-2*t)
def wgt(y, z):
    wy = ss((y-Y_IN)/(Y_FULL0-Y_IN)) * (1.0-ss((y-Y_FULL1)/(Y_OUT-Y_FULL1)))
    wz = ss((z-Z_IN)/(Z_FULL0-Z_IN)) * (1.0-ss((z-Z_FULL1)/(Z_OUT-Z_FULL1)))
    return wy*wz
def run():
    t0 = time.time(); R = {'ver': VER, 'gap': GAP}
    lin = bpy.data.objects['CKPT_Liner']; src = bpy.data.meshes.get('CKPT_Liner__src')
    if src is None: src = lin.data
    if src.get('relief') == VER: R['skipped'] = 'already applied'; json.dump(R, open(OUT, 'w')); return R
    pre = bpy.data.meshes.get('CKPT_Liner__src_prerelief')
    if pre is None:
        pre = src.copy(); pre.name = 'CKPT_Liner__src_prerelief'; pre.use_fake_user = True
    M = lin.matrix_world; Mi = M.inverted()
    dg = bpy.context.evaluated_depsgraph_get(); fo = bpy.data.objects['FUS_Body'].evaluated_get(dg); fm = fo.to_mesh()
    SK = BVHTree.FromPolygons([fo.matrix_world @ v.co for v in fm.vertices], [tuple(p.vertices) for p in fm.polygons]); fo.to_mesh_clear()
    LT = BVHTree.FromPolygons([M @ v.co for v in pre.vertices], [tuple(p.vertices) for p in pre.polygons])
    ny = int(round((GY[1]-GY[0])/GY[2]))+1; nz = int(round((GZ[1]-GZ[0])/GZ[2]))+1
    D = {}; stat = {}
    for sg, tag in ((1.0, 'L'), (-1.0, 'R')):
        g = [[0.0]*nz for _ in range(ny)]
        for i in range(ny):
            y = GY[0]+i*GY[2]
            for k in range(nz):
                z = GZ[0]+k*GZ[2]; w = wgt(y, z)
                if w <= 0: continue
                o = Vector((sg*0.40, y, z)); d = Vector((sg, 0.0, 0.0))
                hl = LT.ray_cast(o, d, 1.0); hs = SK.ray_cast(o, d, 1.0)
                if hl[0] is None or hs[0] is None: continue
                g[i][k] = w*max(0.0, abs(hs[0].x)-abs(hl[0].x)-GAP)
        for _ in range(BLUR):                                  # 3x3 box blur (keeps the field smooth across the ray samples)
            h = [[0.0]*nz for _ in range(ny)]
            for i in range(ny):
                for k in range(nz):
                    s = 0.0; n = 0
                    for di in (-1, 0, 1):
                        for dk in (-1, 0, 1):
                            if 0 <= i+di < ny and 0 <= k+dk < nz: s += g[i+di][k+dk]; n += 1
                    h[i][k] = s/n
            g = h
        D[tag] = g; stat[tag] = round(max(max(r) for r in g)*1000, 1)
    def field(tag, y, z):
        fy = (y-GY[0])/GY[2]; fz = (z-GZ[0])/GZ[2]
        if fy < 0 or fz < 0 or fy > ny-1 or fz > nz-1: return 0.0
        i = min(int(fy), ny-2); k = min(int(fz), nz-2); a = fy-i; b = fz-k; g = D[tag]
        return (g[i][k]*(1-a)*(1-b)+g[i+1][k]*a*(1-b)+g[i][k+1]*(1-a)*b+g[i+1][k+1]*a*b)
    moved = 0; dmax = 0.0
    for v in src.vertices:
        p = M @ v.co
        if abs(p.x) < 0.45: continue
        tag = 'L' if p.x > 0 else 'R'; dd = field(tag, p.y, p.z)
        if dd <= 1e-5: continue
        v.co = Mi @ Vector((p.x+(dd if p.x > 0 else -dd), p.y, p.z)); moved += 1; dmax = max(dmax, dd)
    src.update(); src['relief'] = VER
    R.update(moved=moved, dmax_mm=round(dmax*1000, 1), field_max_mm=stat, t=round(time.time()-t0, 1), ok=True)
    json.dump(R, open(OUT, 'w')); return R
def undo():
    src = bpy.data.meshes.get('CKPT_Liner__src'); pre = bpy.data.meshes.get('CKPT_Liner__src_prerelief'); R = {'undo': False}
    if src is not None and pre is not None and src.get('relief'):
        for v, q in zip(src.vertices, pre.vertices): v.co = q.co
        src.update(); del src['relief']; R['undo'] = True
    json.dump(R, open(OUT, 'w')); return R
if __name__ == '__main__':
    result = undo() if globals().get('MODE') == 'undo' else run()
