# DO328JET - preview pose of the main entrance door.  exec() with POSE = 'open' or 'closed' (default 'closed').
import bpy, math
POSE = globals().get('POSE', 'closed')
door = bpy.data.objects["DOOR_Main_L"]
ang = math.radians(door.get("open_angle_deg", 130.0)) if POSE == 'open' else 0.0
door.rotation_mode = 'XYZ'; door.rotation_euler = (0.0, ang, 0.0)
for n, vis in (("DOOR_MainRails_L", POSE == 'open'), ("DOOR_MainRailsStowed_L", POSE != 'open'),
               ("DOOR_MainStairs_L", True), ("DOOR_MainStepLights_L", True), ("DOOR_MainFlipStep_L", True)):
    o = bpy.data.objects.get(n)
    if o: o.hide_viewport = not vis; o.hide_render = not vis
fs = bpy.data.objects.get("DOOR_MainFlipStep_L")
if fs: fs.rotation_mode = 'XYZ'; fs.rotation_euler = (0.0, 0.0 if POSE == 'open' else math.radians(fs.get("stow_deg", -90.0)), 0.0)
bpy.context.view_layer.update()
result = {"pose": POSE, "door_rot_y_deg": round(math.degrees(ang), 1)}
