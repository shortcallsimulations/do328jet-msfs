# DO328JET - FA seat preview renders (folded + deployed). exec() after build_faseat.py
import bpy, math, os, json
D = r"C:\dev\do328jet\blender"
g = {'__name__': '__main__', 'SHOTS': []}
exec(open(D+"\\xd_render.py", encoding="utf-8").read(), g)
pan = bpy.data.objects["CAB_FASeatPan"]; done = []
hide = [o for o in bpy.data.objects if o.name.startswith("CAB_Seat") or o.name in ("CAB_Bin_L",)]
for pose, ang in (("folded", pan.get("stow_deg", 90.0)), ("deployed", 0.0)):
    pan.rotation_euler = (math.radians(ang), 0, 0); bpy.context.view_layer.update()
    done.append(g['look']("fa_%s_cabin" % pose, (0.10, 7.2, 3.05), (0.55, 5.05, 2.35), 24, clip=0.05))
    done.append(g['look']("fa_%s_34" % pose, (-0.25, 6.1, 2.75), (0.55, 5.05, 2.25), 20, clip=0.05))
    done.append(g["ortho"]("fa_%s_side" % pose, (2.0, 5.3, 2.55), (90, 0, 90), 2.0, clip=2.0-0.52))
pan.rotation_euler = (math.radians(pan.get("stow_deg", 90.0)), 0, 0)
open(D+"\\_fa_render.json", "w").write(json.dumps(done))
