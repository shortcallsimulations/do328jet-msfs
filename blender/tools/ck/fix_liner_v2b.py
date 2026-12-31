# DO328JET - cockpit corner clean-up v2b (2026-10-16): the lining round the bead / post foot.  With the light lip block gone (v2) the
# lining's window-foot border (pressed into that block since v0.70) showed as teeth under the bead and spikes at the post foot.  Now every
# lining vertex in the border zone (aft of the bead to cy + BOX_DY, up to cz + BOX_DZ, out to |BL| UE + BOX_DU) goes onto the soffit's
# ruled line carried on past the bead (+ liner_clr), i.e. the soffit continues smoothly behind the black piping instead of a jagged edge.
# Runs _shelf70.py (idempotent via 'pre70') with the v2 overrides and this border rule patched in.  Result in LINER2B.
import bpy
B = r"C:\dev\do328jet\blender"
R_ = 0.0065
LIP2 = [(-0.0005, -R_-0.0012), (0.5*R_, -0.866*R_-0.0008), (0.75*R_, -0.66*R_-0.0004)]
BOX_DY = globals().get('BOX_DY', 0.14); BOX_DZ = globals().get('BOX_DZ', 0.10); BOX_DU = globals().get('BOX_DU', 0.04)
s70 = open(B+r"\_shelf70.py", encoding='utf-8').read()
key0 = "V76 = GL['v76']; CLR = V76.get('liner_clr', 0.004)"
key1 = """        if N['UT']+0.003 <= u <= N['UE']+0.015:                  # window-foot border round / aft of the bead: into the lip block
            cy, cz = N['bead_c'](min(u, N['UE'])); K = N['top_line'](min(u, N['UE']))
            if K[0]-0.006 <= p.y <= cy+0.07 and K[1]-0.020 <= p.z <= cz+0.005:     # v0.70b: down to 20 mm under the lip (teeth)
                cls[i] = 'border'; dz[i] = min(max(p.z, cz+V76L[0][1]+0.003), cz+V76L[2][1]-0.002)-p.z; dyb[i] = min(p.y, cy+V76L[1][0]-0.002)-p.y; cnt['border'] += 1; continue"""
new1 = """        if N['UT']+0.003 <= u <= N['UE']+BOX_DU:                 # v2b: border round / aft of the bead -> the soffit's ruled line carried on
            ue = min(u, N['UE']); cy, cz = N['bead_c'](ue); K = N['top_line'](ue)
            if K[0]-0.006 <= p.y <= cy+BOX_DY and K[1]-0.030 <= p.z <= cz+BOX_DZ:
                f = N['foot_c'](ue, sg); tt = (p.y-f[0])/(K[0]-f[0]); zs = f[1]+(K[1]-f[1])*tt
                cls[i] = 'border'; dz[i] = zs+CLR-p.z; cnt['border'] += 1; continue"""
key2 = "            if cls[i] != 'border':\n"
new2 = "            if True:\n"
for k in (key0, key1, key2): assert k in s70, k[:60]
s70 = s70.replace(key0, "V76 = GL['v76']; V76.update(globals().get('V76_OVR', {})); CLR = V76.get('liner_clr', 0.004)").replace(key1, new1).replace(key2, new2)
g = {'__name__': '__s70b__', 'V76_OVR': {'k_dy': 0.0, 'k_dz': 0.0, 'lip': LIP2}, 'BOX_DY': BOX_DY, 'BOX_DZ': BOX_DZ, 'BOX_DU': BOX_DU}
exec(s70, g)
LINER2B = {k: g['SHELF70'].get(k) for k in ('pre70', 'shelf', 'cap', 'border', 'ext', 'free', 'skin_clamped', 'dz_max_mm', 'dz_min_mm', 'sec')}
result = LINER2B
