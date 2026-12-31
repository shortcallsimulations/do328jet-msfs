# DO328JET v0.70 glareshield-ends review renders (comparison only; nothing saved).  exec'd with globals TAG (str), JOBS (list of view
# names), HIDE (extra objects hidden in every view), OUT (folder).  Views: W = TMP_WideCam (the author's wide photo between the seats, solved
# camera), P = TMP_PhotoCam (his LH phone photo), E / C / F / B = captain eye / close / F-O view / low view of the LH end, ER / CR / FR /
# BR = the same mirrored for the RH end.  Workbench, material colours, outdoor studio light as the earlier review sheets.
import bpy, os, json
from mathutils import Vector
sc = bpy.context.scene; D = bpy.data
TAG = globals().get('TAG', 'x'); JOBS = globals().get('JOBS', ['W']); HIDE = list(globals().get('HIDE', []))
OUT = globals().get('OUT', r"C:\dev\do328jet\blender\review\gs_end_v070")
os.makedirs(OUT, exist_ok=True)
VIEWS = {'E': ((0.436, 3.94, 3.08), (0.66, 3.30, 2.70), 40), 'C': ((0.48, 3.62, 2.88), (0.62, 3.36, 2.80), 30),
         'F': ((-0.30, 3.90, 3.02), (0.60, 3.32, 2.76), 40), 'B': ((0.40, 3.78, 2.86), (0.64, 3.30, 2.78), 32)}
for k in list(VIEWS):
    (a, b, l) = VIEWS[k]; VIEWS[k+'R'] = ((-a[0], a[1], a[2]), (-b[0], b[1], b[2]), l)
def mkcam(name, loc, tgt, lens):
    cd = D.cameras.get(name) or D.cameras.new(name)
    ob = D.objects.get(name) or D.objects.new(name, cd)
    if ob.name not in sc.collection.objects: sc.collection.objects.link(ob)
    ob.location = loc; ob.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens; cd.clip_start = 0.01
    return ob
sh = sc.display.shading; rd = sc.render
OLD = dict(cam=sc.camera, eng=rd.engine, rx=rd.resolution_x, ry=rd.resolution_y, rp=rd.resolution_percentage, fp=rd.filepath,
           light=sh.light, color=sh.color_type, studio=sh.studio_light, wsl=sh.use_world_space_lighting, rot=sh.studiolight_rotate_z)
HID0 = [n for n in json.load(open(r"C:\dev\do328jet\blender\review\gs_end_v069\_r_h2b.json"))['hidden']]
ALWAYS = ['FUS_Wiper_L', 'FUS_Wiper_R']
changed = []
def hide(names):
    for n in names:
        o = D.objects.get(n)
        if o is not None and not o.hide_render: o.hide_render = True; changed.append(o)
RV = {'done': [], 'tag': TAG}
try:
    rd.engine = 'BLENDER_WORKBENCH'; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
    sh.studio_light = 'outdoor.sl'; sh.use_world_space_lighting = True; sh.studiolight_rotate_z = 2.6
    hide(ALWAYS + HIDE)
    for j in JOBS:
        extra = []
        if j == 'W':
            cam = D.objects['TMP_WideCam']; W, H = 2576, 1717
        elif j == 'P':
            cam = D.objects['TMP_PhotoCam']; W, H = 1206, 2622
            for n in HID0:
                o = D.objects.get(n)
                if o is not None and not o.hide_render: o.hide_render = True; extra.append(o)
        else:
            cam = mkcam('TMP_RV_'+j, *VIEWS[j]); W, H = 1600, 1000
        sc.camera = cam; rd.resolution_x, rd.resolution_y, rd.resolution_percentage = W, H, 100
        rd.filepath = os.path.join(OUT, '%s_%s.png' % (j, TAG)); bpy.ops.render.render(write_still=True); RV['done'].append(j)
        for o in extra: o.hide_render = False
finally:
    for o in changed: o.hide_render = False
    sc.camera = OLD['cam']; rd.engine = OLD['eng']; rd.resolution_x, rd.resolution_y, rd.resolution_percentage, rd.filepath = OLD['rx'], OLD['ry'], OLD['rp'], OLD['fp']
    sh.light = OLD['light']; sh.color_type = OLD['color']; sh.studio_light = OLD['studio']; sh.use_world_space_lighting = OLD['wsl']; sh.studiolight_rotate_z = OLD['rot']
    for o in [o for o in D.objects if o.name.startswith('TMP_RV_')]:
        cd = o.data; D.objects.remove(o)
        if cd and cd.users == 0: D.cameras.remove(cd)
