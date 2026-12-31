# DO328JET glareshield v7 trial runner: build_glare.py (panel frame) -> _register.py (apply +0.115) -> renders from the shifted photo
# cameras + pilot / corner views (_camrend.py).  exec() from execute_blender_code; it schedules itself on a timer and writes _v7run.json.
import bpy, json, os, time, traceback, math
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_v7run.json"
RENDER = globals().get('RENDER', True); TAG = globals().get('TAG', 'r7c')
def _cams():
    cams = json.load(open(SCR+r"\cams_reg.json")); C = []
    for c in cams:
        c2 = dict(c); c2['name'] = c['name'].replace('reg_', TAG+'_'); c2['C'] = [c['C'][0], c['C'][1], c['C'][2]+0.115]; c2['scale'] = 1.0; C.append(c2)
    p = math.radians(9.2)
    C.append({'name': TAG+'_pilot', 'R': [[-1, 0, 0], [0, math.sin(p), -math.cos(p)], [0, -math.cos(p), -math.sin(p)]], 'C': [0.436, 4.15, 3.115], 'f': 840.0, 'W': 1720, 'H': 720})
    C.append({'name': TAG+'_cornerL', 'R': [[-0.8588195049666939, -0.5122783012082034, 0.0], [-0.16118277289780902, 0.2702181780933857, -0.9492113831749304], [0.4862603948603424, -0.8152012502070445, -0.3146390790272807]], 'C': [0.36, 4.05, 3.06], 'f': 1100.0, 'W': 1400, 'H': 900})
    C.append({'name': TAG+'_cornerLc', 'R': [[-0.7904150521752437, -0.612571665435814, 0.0], [-0.14689334444586932, 0.18953979928499262, -0.9708228519377322], [0.5946985712546433, -0.7673529951672815, -0.2397978109897755]], 'C': [0.0, 4.25, 3.05], 'f': 1300.0, 'W': 1400, 'H': 900})
    return C
STATE = {'step': 0}
def _job():
    r = {}
    try:
        if STATE['step'] == 0:
            t0 = time.time(); g = {'__name__': '__main__'}
            exec(open(SCR+r"\build_glare.py", encoding='utf-8').read(), g)
            r['glare'] = {'t': round(time.time()-t0, 1), 'face_mm': g['result']['checks'].get('face_mm')}
            g2 = {'DZ': 0.115, 'MODE': 'apply'}; exec(open(SCR+r"\_register.py", encoding='utf-8').read(), g2); g2['_run']()
            r['register'] = json.load(open(SCR+r"\_register_result.json"))
            bpy.ops.wm.save_mainfile()
            json.dump(r, open(OUT, 'w'), default=str)
            if RENDER:
                STATE['step'] = 1; return 0.5
            return None
        if STATE['step'] == 1:
            g3 = {'CAMS': _cams()}; exec(open(SCR+r"\_camrend.py", encoding='utf-8').read(), g3); g3['_run']()
            r = json.load(open(OUT)); r['render'] = json.load(open(SCR+r"\_camrend_result.json")); json.dump(r, open(OUT, 'w'), default=str)
            return None
    except Exception:
        r['err'] = traceback.format_exc()[-4000:]; json.dump(r, open(OUT, 'w'), default=str); return None
