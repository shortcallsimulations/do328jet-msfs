# DO328JET - cabin fit-check renders (Workbench).  exec() after build_cabin2.py (+ door_anim.py); SHOTS = [...] picks presets.
import bpy, math
SCR = r"C:\dev\do328jet\blender"
g = {'SHOTS': []}; exec(open(SCR+r"\xd_render.py", encoding="utf-8").read(), g); look = g['look']; _ortho = g['ortho']
def ortho(*a, **k):
    g['cam'].data.sensor_fit = 'AUTO'; return _ortho(*a, **k)       # ortho_scale = the larger image side
scn = bpy.context.scene; SHOTS = globals().get('SHOTS', []); done = []; FW = 1.760
def at(f): scn.frame_set(f); bpy.context.view_layer.update()
def interior_only():
    """hide everything outside the fuselage section views need (wings, engines, gear, tail...)"""
    keep = lambda o: (o.name.startswith(("CAB_", "CKPT_", "DOOR_", "HATCH_", "FUS_Body", "GLASS_")) or
                      any(c.name.startswith("INT_") for c in o.users_collection))
    hid = []
    for o in scn.objects:
        if o.type in ('MESH', 'CURVE') and not o.hide_render and not keep(o): o.hide_render = True; hid.append(o)
    return hid
def restore(hid):
    for o in hid: o.hide_render = False
def hide(names):
    hid = []
    for n in names:
        o = bpy.data.objects.get(n)
        if o and not o.hide_render: o.hide_render = True; hid.append(o)
    return hid
at(0)
PLAN = dict(cy=10.19, S=11.2, res=(760, 3040), cut=2.95)
if 'plan' in SHOTS:            # plan, section at WL 2.95 (below the bins, above the seat backs); nose up, LH left
    h = interior_only()
    done.append(ortho("c2_plan", (0.0, PLAN['cy'], 9.0), (0, 0, 180), PLAN['S'], res=PLAN['res'], clip=9.0-PLAN['cut']))
    restore(h)
if 'sec' in SHOTS:             # cross-section looking forward, cut at STA 9.40 (just ahead of L05 / R05)
    h = interior_only()
    done.append(ortho("c2_sec_940", (0.0, 16.0, 2.55), (90, 0, 180), 2.8, res=(1400, 1400), clip=16.0-9.40))
    done.append(ortho("c2_sec_1390", (0.0, 16.0, 2.55), (90, 0, 180), 2.8, res=(1400, 1400), clip=16.0-13.90))
    restore(h)
if 'photos' in SHOTS:          # views from about where the author's photos were taken
    done.append(look("c2_ph_doorway", (0.42, 8.6, FW+1.18), (0.02, 4.95, FW+1.25), 30))
    done.append(look("c2_ph_fwd_rh", (0.40, 7.15, FW+1.30), (-0.55, 5.10, FW+0.85), 24))
    done.append(look("c2_ph_galley", (0.10, 14.45, FW+1.50), (-0.50, 13.70, FW+1.00), 16, clip=0.02))
if 'galley' in SHOTS:          # galley aft face elevation (from the vestibule, looking forward)
    done.append(ortho("c2_galley_face", (-0.50, 14.45, FW+0.95), (90, 0, 180), 2.1, res=(1400, 1400), clip=0.02))
    done.append(look("c2_galley_34", (0.30, 14.40, FW+1.55), (-0.45, 13.80, FW+0.90), 22, clip=0.02))
if 'lav' in SHOTS:
    done.append(look("c2_lav_ext", (0.38, 13.55, FW+1.55), (-0.30, 14.55, FW+0.95), 24))
    for f in (0, 50, 100):
        at(f); done.append(ortho("c2_lav_plan_%03d" % f, (-0.45, 14.95, 9.0), (0, 0, 180), 1.8, res=(1000, 1000), clip=9.0-(FW+1.20)))
    at(100)
    done.append(look("c2_lav_int", (-0.14, 14.56, FW+1.58), (-0.55, 15.32, FW+0.50), 12, clip=0.01))
    h = interior_only()
    done.append(ortho("c2_lav_side", (3.0, 14.95, FW+0.95), (90, 0, 90), 2.0, res=(1400, 1400), clip=3.0-(-0.05)))
    restore(h); at(0)
if 'exits' in SHOTS:
    done.append(look("c2_exitL", (0.12, 13.30, FW+1.55), (0.95, 11.96, FW+0.80), 22))
    done.append(look("c2_exitR", (0.30, 6.85, FW+1.50), (-0.95, 5.45, FW+0.80), 22))
if 'seats' in SHOTS:
    done.append(look("c2_seat_single", (0.10, 6.95, FW+1.15), (0.78, 7.95, FW+0.50), 26))
    done.append(look("c2_seat_double", (0.32, 7.55, FW+1.20), (-0.50, 8.75, FW+0.50), 26))
    done.append(look("c2_seat_backs", (0.30, 11.75, FW+1.35), (-0.40, 10.60, FW+0.75), 24))
    done.append(look("c2_seat_under", (0.32, 8.20, FW+0.45), (-0.45, 8.90, FW+0.20), 24))
if 't3' in SHOTS:              # Type III exits, re-solved against the seats (door_anim v1.1)
    for f in (0, 40, 80):
        at(f); done.append(look("c2_t3L_%03d" % f, (0.05, 13.0, FW+1.45), (1.0, 11.96, FW+0.85), 26))
    for f in (0, 40, 80):
        at(f); done.append(look("c2_t3R_%03d" % f, (0.25, 6.95, FW+1.45), (-1.0, 5.45, FW+0.85), 26))
    at(0)
if 'aft' in SHOTS:             # looking aft along the aisle (galley, lav, rear partition)
    done.append(look("c2_aisle_aft", (0.30, 10.6, FW+1.60), (-0.05, 15.3, FW+0.95), 28))
at(0)
result = {"done": done}
