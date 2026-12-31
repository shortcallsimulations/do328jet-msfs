# DO328JET v0.70 (2026-10-14) - glareshield ends v7.6: the windshield reveals' bottom strip outboard of the tongue stood out under / aft
# of the new bead (light-grey shards in the t5 trial) - their vertices round / aft of the bead go into the light lip block under it (same
# rule as _shelf70.py 'border').  Run after the reveals are final (after _reveal61 / the trial's restore).  Not idempotent by itself, but
# a second run finds nothing outside the block.  NAMES (global) = objects to treat.  Result -> HIDE70.
import bpy, math
from mathutils import Vector
SCR = r"C:\dev\do328jet\blender"
NAMES = globals().get('NAMES', ['CKPT_Reveal_Windshield_L', 'CKPT_Reveal_Windshield_R'])
MPG = {}; exec(open(SCR+r"\mainpanel_geom.py", encoding="utf-8").read(), MPG)
KG = {}; exec(open(SCR+r"\ckpt_geom.py", encoding="utf-8").read(), KG)
GL = MPG['GLARE']
N = {'G76': dict(GLARE=GL, V7=GL['v7'], V76=GL['v76'], WING=MPG['WING'], SHOULDER=MPG['PANEL_SHOULDER'], P0=tuple(KG['PANEL_P0']),
                 TILT=KG['PANEL_TILT'], skin=None)}
exec(open(SCR+r"\gs76.py", encoding="utf-8").read(), N); V76L = GL['v76']['lip']
DY0 = float(globals().get('DY0', 0.006)); DZ0 = float(globals().get('DZ0', 0.010))   # zone below / forward of the lip bottom (v0.70b: 0.02 / 0.03)
HIDE70 = {}
for n in NAMES:
    ob = bpy.data.objects.get(n)
    if ob is None or ob.type != 'MESH': HIDE70[n] = 'missing'; continue
    M = ob.matrix_world; Mi = M.inverted(); moved = 0; mx = 0.0
    for v in ob.data.vertices:
        p = M @ v.co; u = abs(p.x)
        if not (N['UT']+0.003 <= u <= N['UE']+0.015): continue
        cy, cz = N['bead_c'](min(u, N['UE'])); K = N['top_line'](min(u, N['UE']))
        if K[0]-DY0 <= p.y <= cy+0.07 and K[1]-DZ0 <= p.z <= cz+0.005:
            q = Vector((p.x, min(p.y, cy+V76L[1][0]-0.002), min(max(p.z, cz+V76L[0][1]+0.003), cz+V76L[2][1]-0.002)))
            d = (q-p).length
            if d > 1e-6: v.co = Mi @ q; moved += 1; mx = max(mx, d)
    ob.data.update(); HIDE70[n] = {'moved': moved, 'max_mm': round(mx*1000, 1)}
result = HIDE70
