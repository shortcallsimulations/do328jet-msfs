# read-only: PFD bezel front top-outboard corner in the saved backups (which save introduced the slanted top)
import bpy, json, os
M = r"<DO328 Jet folder>\Model"
FILES = ['DO328JET_Exterior_v075.blend', 'DO328JET_Exterior_pre_cdu4.blend', 'DO328JET_Exterior_pre_du4.blend', 'DO328JET_Exterior_pre_sw3.blend',
         'DO328JET_Exterior_pre_r855.blend', 'DO328JET_Exterior_pre_gw2.blend', 'DO328JET_Exterior_pre_gsflat.blend', 'DO328JET_Exterior_pre_wf.blend',
         'DO328JET_Exterior_pre_ns3.blend', 'DO328JET_Exterior_pre_cr.blend', 'DO328JET_Exterior_pre_v082.blend', 'DO328JET_Exterior.blend']
R = {}
for f in FILES:
    try:
        with bpy.data.libraries.load(os.path.join(M, f), link=False) as (src, dst):
            dst.objects = [n for n in ('CKPT_DU_PFD_L_Bezel', 'CKPT_DU_MFD_L_Bezel') if n in src.objects]
        r = {}
        for o in dst.objects:
            if o is None: continue
            me = o.data; zmax = max(v.co.z for v in me.vertices)
            fr = [p for p in me.polygons if p.normal.z > 0.9 and min(me.vertices[i].co.z for i in p.vertices) > zmax - 0.004]
            P = [me.vertices[i].co for p in fr for i in p.vertices]
            tl = max(P, key=lambda p: -p.x + p.y); tr = max(P, key=lambda p: p.x + p.y)
            r[o.name] = {'v': len(me.vertices), 'TL': [round(tl.x * 1000, 1), round(tl.y * 1000, 1)], 'TR': [round(tr.x * 1000, 1), round(tr.y * 1000, 1)], 'zmax': round(zmax * 1000, 2)}
            m = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(m)
        R[f] = r
    except Exception as e:
        R[f] = str(e)
json.dump(R, open(r"C:\dev\do328jet\blender\tools\ck\du_uv\_du_hist.json", 'w'), indent=1)
print('DUHIST_DONE')
