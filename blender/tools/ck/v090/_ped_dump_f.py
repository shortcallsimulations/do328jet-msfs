# run the batch F patch (no checks) in a background Blender and dump pedal geometry (never saves)
import bpy, json
g = {'__name__': '__patch__', 'ARGS': {'check': False, 'check_gear': False}}
p = r"C:\dev\do328jet\blender\tools\ck\v090\_v090f_build.py"
exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), g)
D = bpy.data; out = {'result': g.get('RESULT')}
for n in ('CKPT_Pedal_L1', 'CKPT_Pedal_L2', 'CKPT_PedalArm_L1', 'CKPT_PedalArm_L2', 'CKPT_PedalChannel_L1', 'CKPT_PedalChannel_L2', 'CKPT_PedalBox_L',
          'CKPT_PedalPlacard_L', 'CKPT_PedalCrank_L', 'CKPT_ColumnBoot_L', 'CKPT_FootwellFwd', 'CKPT_FootwellFloorFwd', 'CKPT_Pedestal'):
    o = D.objects.get(n)
    if not o: out[n] = None; continue
    P = [o.matrix_world @ v.co for v in o.data.vertices]
    mn = [round(min(q[i] for q in P), 4) for i in range(3)]; mx = [round(max(q[i] for q in P), 4) for i in range(3)]
    nrm = [0, 0, 0]
    for f in o.data.polygons:
        w = (o.matrix_world.to_3x3() @ f.normal); 
        for i in range(3): nrm[i] += w[i] * f.area
    out[n] = dict(mn=mn, mx=mx, nv=len(P), nf=len(o.data.polygons), hide=o.hide_render, mat=[m.name for m in o.data.materials],
                  loc=[round(c, 4) for c in o.matrix_world.translation], area_normal_sum=[round(c, 5) for c in nrm])
# pedestal cross-section near the toe board
pe = D.objects['CKPT_Pedestal']; Q = [pe.matrix_world @ v.co for v in pe.data.vertices]
sec = {}
for q in Q:
    if 2.70 <= q.y <= 2.90 and q.z < 2.30:
        k = round(q.y, 2); s = sec.setdefault(k, [9, -9, 9]); s[0] = min(s[0], round(q.x, 4)); s[1] = max(s[1], round(q.x, 4)); s[2] = min(s[2], round(q.z, 4))
out['pedestal_low_section'] = sorted(sec.items())
json.dump(out, open(r"C:\dev\do328jet\blender\tools\ck\v090\_ped_dump_f.json", 'w'), indent=1)
