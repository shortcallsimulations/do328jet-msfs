# DO328JET - exterior-detail preview renders (Workbench, cavity on).  exec() then call look()/ortho(); SHOTS picks presets.
import bpy, math, os
from mathutils import Vector, Euler
OUT = r"C:\dev\do328jet_model\previews"
scn = bpy.context.scene
scn.render.engine = 'BLENDER_WORKBENCH'
sh = scn.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.cavity_ridge_factor = 1.0; sh.cavity_valley_factor = 1.0; sh.curvature_ridge_factor = 1.0; sh.curvature_valley_factor = 1.5
sh.show_shadows = False; sh.show_specular_highlight = True
scn.render.film_transparent = False; scn.render.resolution_percentage = 100
cam = bpy.data.objects.get("PrevCam")
if cam is None:
    cam = bpy.data.objects.new("PrevCam", bpy.data.cameras.new("PrevCam")); scn.collection.objects.link(cam)
scn.camera = cam
def _go(name, res):
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.filepath = os.path.join(OUT, name+".png"); bpy.ops.render.render(write_still=True); return scn.render.filepath
def look(name, loc, target, lens, res=(1600, 1000), clip=0.02):
    cam.data.type = 'PERSP'; cam.data.lens = lens; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36
    cam.data.clip_start = clip; cam.data.clip_end = 200
    cam.location = Vector(loc); d = Vector(target)-Vector(loc); cam.rotation_mode = 'XYZ'
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return _go(name, res)
def ortho(name, loc, rot_deg, scale, res=(1600, 1000), clip=0.02):
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = scale; cam.data.clip_start = clip; cam.data.clip_end = 200
    cam.location = Vector(loc); cam.rotation_mode = 'XYZ'; cam.rotation_euler = Euler([math.radians(a) for a in rot_deg])
    return _go(name, res)
done = []
SHOTS = globals().get('SHOTS', [])
if 'tail_L' in SHOTS:   # LH side of the tail, ortho
    done.append(ortho("xd_tail_L", (8.0, 20.6, 5.4), (90, 0, 90), 5.6))
if 'tail_L34' in SHOTS:
    done.append(look("xd_tail_L34", (4.5, 16.5, 6.2), (0.0, 20.8, 5.2), 40))
if 'cone_L' in SHOTS:
    done.append(look("xd_cone_L", (2.2, 19.6, 3.2), (0.0, 20.7, 3.0), 40))
if 'cone_R' in SHOTS:
    done.append(look("xd_cone_R", (-2.2, 19.6, 3.2), (0.0, 20.7, 3.0), 40))
if 'cone_B' in SHOTS:
    done.append(look("xd_cone_B", (0.0, 18.9, 1.2), (0.0, 20.3, 2.5), 32))
if 'ht_below' in SHOTS:
    done.append(look("xd_ht_below", (-1.8, 23.6, 5.0), (-1.6, 21.6, 7.0), 30))
if 'fin_top' in SHOTS:
    done.append(look("xd_fin_top", (2.2, 23.6, 8.4), (0.0, 22.0, 7.4), 35))
if 'ant_top' in SHOTS:
    done.append(look("xd_ant_top", (3.2, 2.0, 5.2), (0.0, 7.5, 3.8), 30))
if 'ant_bot' in SHOTS:
    done.append(look("xd_ant_bot", (2.6, 3.0, 0.2), (0.0, 6.2, 1.25), 30))
if 'ant_side' in SHOTS:
    done.append(ortho("xd_ant_side", (9.0, 11.0, 2.6), (90, 0, 90), 19.0, res=(1900, 600)))
if 'hf' in SHOTS:
    done.append(look("xd_hf", (-5.5, 13.5, 6.0), (0.0, 18.4, 5.0), 30))
if 'dorsal' in SHOTS:
    done.append(look("xd_dorsal", (2.8, 9.4, 5.2), (0.0, 13.0, 3.9), 32))
if 'front' in SHOTS:
    done.append(look("xd_front", (0.0, -14.0, 2.6), (0.0, 8.0, 1.9), 60))
if 'lights_side' in SHOTS:
    done.append(look("xd_lights_side", (4.5, 8.5, 1.2), (0.0, 10.5, 1.6), 30))
if 'acl' in SHOTS:
    done.append(look("xd_acl", (2.2, 11.0, 0.35), (0.0, 13.6, 1.25), 32))
result = {"done": done}
