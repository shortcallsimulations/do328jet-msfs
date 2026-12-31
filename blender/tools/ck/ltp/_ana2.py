import bpy, bmesh
F = Face(r"C:\dev\do328jet\blender\tools\ck\swd\swd_grid.json")
o = bpy.data.objects['CKPT_SidePanel_L']; s = 1
bm = bmesh.new(); bm.from_mesh(o.data)
dele, sv, be = cut_scoop(bm, s, F)
def region(v): return 3.70 < v.co.y < 4.20 and 2.45 < v.co.z < 2.75
loop, closed, adj = loop_from(bm, be, region)
L = [(round(v.co.y, 4), round(v.co.z, 4), round(dpoly((v.co.y, v.co.z), SCOOP) * 1000, 2), round(dpoly((v.co.y, v.co.z), CUP) * 1000, 2), round(s * v.co.x - F.FX(v.co.y, v.co.z), 5)) for v in loop]
onR = [i for i, t in enumerate(L) if t[2] < 0.35]
deg = {}
for v, w in adj.items(): deg[len(w)] = deg.get(len(w), 0) + 1
result = {'n_del': len(dele), 'n_be': len(be), 'loop_n': len(loop), 'closed': closed, 'deg': deg, 'n_onR': len(onR),
          'loop_near_cup': [t for t in L if t[3] < 0.5 or (t[0] > 3.89 and t[1] < 2.70)][:40], 'first_last_onR': [L[onR[0]], L[onR[-1]]] if onR else None,
          'onR_contig': (onR[-1] - onR[0] + 1 == len(onR)) if onR else None, 'ring_depth_max_mm': round(max(abs(L[i][4]) for i in onR) * 1000, 3) if onR else None}
bm.free()
