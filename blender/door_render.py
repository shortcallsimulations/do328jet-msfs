# DO328JET - door animation check renders (Workbench): exec() with SHOTS = [...]; poses via scene frames (0 closed .. 100 open)
import bpy, math
SCR = r"C:\dev\do328jet\blender"
g = {'SHOTS': []}; exec(open(SCR+r"\xd_render.py", encoding="utf-8").read(), g); look = g['look']
scn = bpy.context.scene; SHOTS = globals().get('SHOTS', []); done = []
def at(f): scn.frame_set(f); bpy.context.view_layer.update()
if 'main' in SHOTS:
    for f in (0, 14, 40, 56, 75, 100):
        at(f); done.append(look("da_main_%03d" % f, (5.2, 1.6, 2.0), (0.9, 5.5, 2.1), 30))
if 'bag' in SHOTS:
    for f in (0, 12, 45, 75, 100):
        at(f); done.append(look("da_bag_%03d" % f, (4.6, 13.0, 2.6), (1.0, 16.2, 2.6), 32))
if 'svc' in SHOTS:
    for f in (0, 40, 100):
        at(f); done.append(look("da_svc_%03d" % f, (-4.2, 11.8, 2.4), (-1.1, 14.4, 2.5), 32))
if 'arm' in SHOTS:
    at(100); done.append(look("da_bag_arm", (2.4, 16.9, 3.3), (1.15, 16.25, 2.65), 35, clip=0.01))
    done.append(look("da_svc_arm", (-2.3, 15.0, 3.2), (-1.18, 14.4, 2.5), 35, clip=0.01))
if 't3' in SHOTS:
    for f in (0, 40, 55, 100):
        at(f); done.append(look("da_t3L_in_%03d" % f, (-0.3, 10.6, 2.7), (1.0, 11.96, 2.65), 40, clip=0.01))
    at(100); done.append(look("da_t3L_out_100", (4.0, 10.8, 2.9), (1.1, 11.96, 2.7), 35))
    at(100); done.append(look("da_t3R_in_100", (0.4, 6.8, 2.7), (-1.0, 5.45, 2.65), 40, clip=0.01))
if 'roof' in SHOTS:
    for f in (0, 100):
        at(f); done.append(look("da_roof_%03d" % f, (0.5, 5.4, 2.6), (0.0, 4.5, 3.6), 32, clip=0.01))
if 'ext' in SHOTS:
    for f in (0, 100):
        at(f); done.append(look("da_ext_%03d" % f, (2.4, 3.2, 1.6), (1.0, 4.03, 1.85), 35, clip=0.01))
if 'refuel' in SHOTS:
    at(100); done.append(look("da_refuel_100", (-6.1, 8.2, 2.9), (-6.6, 9.6, 3.72), 40, clip=0.01))
at(0)
result = {"done": done}
