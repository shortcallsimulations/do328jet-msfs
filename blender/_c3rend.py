# DO328JET - cabin pass 3 check renders (Workbench).  exec() with SHOTS = [...]
import bpy, math
SCR = r"C:\dev\do328jet\blender"
g = {'__name__': '__main__', 'SHOTS': []}; exec(open(SCR+"\\xd_render.py", encoding="utf-8").read(), g)
SHOTS = globals().get('SHOTS', ['harness', 'fa'])
scn = bpy.context.scene; done = []
scn.frame_set(0)
if 'harness' in SHOTS:
    s = bpy.data.objects["CAB_Seat_L01"]; p = s.matrix_world.translation
    done.append(g['look']("c3_1A_front", (p.x-0.35, p.y-0.55, p.z+1.25), (p.x+0.28, p.y+0.55, p.z+0.75), 26, clip=0.05))
    done.append(g['look']("c3_1A_side", (p.x-0.95, p.y+0.25, p.z+1.15), (p.x+0.25, p.y+0.50, p.z+0.80), 28, clip=0.05))
    done.append(g['look']("c3_1A_rear", (p.x-0.30, p.y+1.45, p.z+1.45), (p.x+0.30, p.y+0.55, p.z+1.00), 28, clip=0.05))
if 'exitrow' in SHOTS:
    done.append(g['look']("c3_exit_L_side", (-0.30, 12.00, 2.75), (1.10, 11.90, 2.35), 24, clip=0.05))
    done.append(g['look']("c3_exit_L_aft", (0.05, 13.05, 2.90), (0.95, 11.85, 2.25), 24, clip=0.05))
if 'fa' in SHOTS:
    pan = bpy.data.objects["CAB_FASeatPan"]; stow = pan.get("stow_deg", 90.0)
    hide = [o for o in bpy.data.objects if o.name.startswith("CAB_Seat") or o.name in ("CAB_Bin_L",)]
    hs = [(o, o.hide_render) for o in hide]
    for o in hide: o.hide_render = True
    for pose, ang in (("folded", stow), ("deployed", 0.0)):
        pan.rotation_euler = (math.radians(ang), 0, 0); bpy.context.view_layer.update()
        done.append(g['look']("fa11_%s_cabin" % pose, (0.10, 7.2, 3.05), (0.55, 5.05, 2.35), 24, clip=0.05))
        done.append(g['look']("fa11_%s_34" % pose, (-0.25, 6.1, 2.75), (0.55, 5.05, 2.25), 20, clip=0.05))
        done.append(g['ortho']("fa11_%s_plan" % pose, (0.55, 5.35, 2.30), (0, 0, 0), 1.3, res=(1300, 1300), clip=0.02))
    pan.rotation_euler = (math.radians(stow), 0, 0)
    for o, h in hs: o.hide_render = h
result = {"done": done}
