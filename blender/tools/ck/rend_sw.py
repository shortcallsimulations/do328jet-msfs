# review renders for the sidewall pass (tools/ck/sidewall_v1.py): exec() with TAG, AFTER (bool: show the SW1_ copies, hide their originals),
# WHICH (list of cam names), MODES ('mat', 'id'), TOPHIDE, optional BASE (name prefixes hidden in both).  Photo cameras = solved on the
# reference photos (the photos themselves stay local, never in the repo).
import bpy, json
from mathutils import Vector
def look(C, T, f=1000.0, W=1400, H=1000, name='x'):
    C = Vector(C); T = Vector(T); z = (C - T).normalized(); x = Vector((0, 0, 1)).cross(z).normalized(); y = z.cross(x)
    return {'name': name, 'R': [list(x), list(-y), list(-z)], 'C': list(C), 'f': f, 'cx': 0, 'cy': 0, 'W': W, 'H': H}
ALL = {
 'uhq': {"R": [[-0.99978, -0.02089, -0.00245], [-0.00261, 0.23882, -0.97106], [0.02088, -0.97084, -0.23882]], "C": [-0.027176, 4.30856, 2.888841], "f": 1181.0, "cx": 0.0, "cy": 0.0, "W": 2910, "H": 1912},
 'blue': {"R": [[-0.999973775325988, 0.007226510576315791, 0.00047561032479093504], [0.0010105527433386498, 0.20426297856722977, -0.9789155297419673], [-0.007171293010579226, -0.9788893773719959, -0.2042649246072917]], "C": [-0.025226720361460887, 4.942953627241635, 2.8236812844449335], "f": 908.850888792683, "cx": 42.04425696062472, "cy": 100.44428689891319, "W": 1206, "H": 824, "scale": 2},
 'phone': {"R": [[-0.9995871782302856, -0.024877330288290977, -0.014373740181326866], [0.01179805863648653, 0.10075069218873978, -0.9948417544364929], [0.026197168976068497, -0.9946005940437317, -0.10041559487581253]], "C": [0.5562140345573425, 3.9499382972717285, 2.839988946914673], "f": 2041.5315806070964, "cx": 100.32536277920008, "cy": -69.20591363310814, "W": 1206, "H": 2622},
}
ALL['eye'] = look((0.436, 4.38, 3.02), (0.74, 3.30, 2.42), 1300, 1600, 1000, 'eye')
ALL['eyeR'] = look((-0.436, 4.38, 3.02), (-0.74, 3.30, 2.42), 1300, 1600, 1000, 'eyeR')
ALL['close'] = look((0.50, 3.66, 2.66), (0.80, 3.22, 2.43), 1500, 1400, 1000, 'close')
ALL['closeR'] = look((-0.50, 3.66, 2.66), (-0.80, 3.22, 2.43), 1500, 1400, 1000, 'closeR')
ALL['tmj'] = {'R': [[-0.500735694160806, -0.8655665270460667, 0.007638838308679703], [-0.5066450485222189, 0.2859192173592313, -0.8133639996659572], [0.7018365617444093, -0.41115056658369714, -0.5817049528727521]], 'C': [0.2356625635962236, 4.100615084263645, 2.974150890013072], 'f': 1204.7, 'cx': -5.5, 'cy': -10.399999999999977, 'W': 1536, 'H': 1024}
ALL['boot'] = look((0.75, 3.75, 2.75), (0.44, 3.33, 2.18), 1400, 1000, 800, 'boot')
ALL['tmjv'] = {'R': [[-0.4946028186749959, -0.8691188665411502, -0.0006690149290870702], [-0.5041016952371737, 0.28750377509902664, -0.8143850810045675], [0.7079897828484226, -0.4024599049918323, -0.5803244715296855]], 'C': [0.2656206843659707, 4.024776683144971, 2.9411083564476503], 'f': 1204.7, 'cx': -5.5, 'cy': -10.4, 'W': 1536, 'H': 1024}   # TMJ Furnishing photo: vanishing points + console / AIRFLOW anchors (v3 sheets)
ALL['tmjh'] = {'R': [[-0.49655858618017584, -0.8679943036567215, -0.0039318329348680525], [-0.4942221420445023, 0.2864505477150756, -0.8207865483953041], [0.7135643242229031, -0.40562540913164724, -0.5712214830195861]], 'C': [0.16345792535720816, 4.379690669742744, 3.039157547811421], 'f': 1204.7, 'cx': -5.5, 'cy': -10.4, 'W': 1536, 'H': 1024}
ALL['ped'] = look((0.476, 4.15, 3.115), (0.48, 3.05, 2.20), 1000, 1400, 1000, 'ped')
ALL['topR'] = {'R': [[0, -1, 0], [-1, 0, 0], [0, 0, -1]], 'C': [-0.70, 3.30, 3.30], 'f': 1, 'cx': 0, 'cy': 0, 'W': 1400, 'H': 1000, 'ortho': 1.30, 'clip': 0.75}
ALL['top'] = {'R': [[0, -1, 0], [-1, 0, 0], [0, 0, -1]], 'C': [0.70, 3.30, 3.30], 'f': 1, 'cx': 0, 'cy': 0, 'W': 1400, 'H': 1000, 'ortho': 1.30, 'clip': 0.75}
ORIG = sorted({o['review_of'] for o in bpy.data.objects if o.name.startswith('SW1_') and o.get('review_of')})
BASE = list(globals().get('BASE', ['CKPT_Seat', 'CKPT_Harness', 'CKPT_Yoke', 'CKPT_Column', 'CKPT_EFB']))
sw = [o for o in bpy.data.objects if o.name.startswith('SW1_')]
for o in sw: o.hide_render = not AFTER
cams = []
for k in WHICH:
    c = dict(ALL[k]); c['name'] = '%s_%s' % (k, TAG); cams.append(c)
g = {'__name__': '__main__', 'CAMS': cams, 'OUT': r"C:\dev\do328jet\blender\review\sw_v076", 'MODES': MODES,
     'HIDE': BASE + (ORIG if AFTER else []) + (['CKPT_PanelWing', 'CKPT_Glare', 'CKPT_GS', 'CKPT_SidePanel', 'CKPT_Liner', 'CKPT_DU', 'CKPT_Panel'] if TOPHIDE else [])}
try:
    exec(open(r"C:\dev\do328jet\blender\tools\ck\rend_photocam.py", encoding='utf-8').read(), g)
finally:
    for o in sw: o.hide_render = True
result = {'done': g['result']['done']}
