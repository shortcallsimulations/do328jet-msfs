# v1.46.2 payload - pedestal flood light = 2LA006672-00 rev C (the author 2026-10-28 "Build and deploy nice job").
#   setloc    DIM / DIM_Click / LAMP origins (knob centred, unit recessed 9.3 mm; LAMP origin = lens centre, rot X 15.5 deg = beam)
#   replace   DIM, DIM_Click, LAMP, LAMP_Lens, LAMP_Lens_Lit, Panel (= black pocket) from world triangles (pf_geom rest pose)
#   new       OH_PEDFLOOD_Face (faceplate, screws, nut / collar, OFF)
#   face_del  OH_Console back plate (2 quads) -> plate with a hole at the pocket (16 tris, M_OH_Back)
import sys, json, hashlib, math, numpy as np; sys.path[:0] = ['/home/claude/do328/v1462']
import pf_geom
out, info = pf_geom.build_all()
OUT = '/mnt/user-data/outputs/v1462/v1462_payload'
TAG = 'v1.46.2 (2026-10-28) pedestal flood light 2LA006672-00: '
meta = {'tag': TAG, 'setloc': {}, 'replace': {}, 'new': {}, 'face_del': {}, 'props': {}, 'info': {'geom': info}}
arr = {}
meta['setloc'] = {'OH_PEDFLOOD_PED_FLOOD_DIM': {'loc': info['knob_loc_m'], 'rot': [0.0, 0.0, 0.0]},
                  'OH_PEDFLOOD_PED_FLOOD_DIM_Click': {'loc': info['knob_loc_m'], 'rot': [0.0, 0.0, 0.0]},
                  'OH_PEDFLOOD_PED_FLOOD_LAMP': {'loc': info['lamp_loc_m'], 'rot': [info['lamp_rot_x'], 0.0, 0.0]}}
REP = {'OH_PEDFLOOD_PED_FLOOD_DIM': (35.0, True, 'soft hex knob (AF 19.2 -> 17.8, 19.05 long) on the datasheet 10.5 mm collar, centred on the unit; white pointer on a flat; rest pointer -176 deg so L:var 0 (+135) points at OFF'),
       'OH_PEDFLOOD_PED_FLOOD_DIM_Click': (35.0, False, 'click box round the new knob'),
       'OH_PEDFLOOD_PED_FLOOD_LAMP': (35.0, True, 'navy wedge lens head, full unit width, 10.5 mm at the knob end (flush with the overhead), top 15.5 deg = datasheet beam; chrome bezel; vent slots'),
       'OH_PEDFLOOD_PED_FLOOD_LAMP_Lens': (60.0, True, 'domed lens glass'),
       'OH_PEDFLOOD_PED_FLOOD_LAMP_Lens_Lit': (60.0, True, 'lit lens disc 0.06 mm over the glass (L:DO328_LTS_PEDLT)'),
       'OH_PEDFLOOD_Panel': (30.0, False, 'black pocket in the slot outline (37.4 x 76.2, 11.3 mm deep below the panel faces); the unit sits recessed in it as in the photo')}
for n, (sd, smooth, note) in REP.items():
    T, mi, mats = out[n]
    arr['rep__%s__T' % n] = np.asarray(T, np.float64); arr['rep__%s__mi' % n] = np.asarray(mi, np.int16)
    meta['replace'][n] = {'mats': list(mats), 'sharp_deg': sd, 'weld': 1e-6, 'smooth': smooth, 'note': note}; meta['info'][n] = len(T)
T, mi, mats = out['OH_PEDFLOOD_Face']
arr['new__OH_PEDFLOOD_Face__T'] = np.asarray(T, np.float64); arr['new__OH_PEDFLOOD_Face__mi'] = np.asarray(mi, np.int16)
meta['new']['OH_PEDFLOOD_Face'] = {'coll': 'OH_PEDFLOOD', 'mats': list(mats), 'smooth': True, 'weld': 1e-6,
                                   'note': 'navy 27 x 75.6 faceplate (datasheet front: blue), 6 face screws, chrome bonding-tab screw, nut + 8 mm collar, OFF (D-DIN Bold 2 mm)'}
meta['info']['OH_PEDFLOOD_Face'] = len(T)
# OH_Console back plate: polys 2766 (front, z -4.4) / 2767 (back, z -6.4), loop triangles as in main ef351ac1
CT = [[[0.29713308811187744, 3.9779715538024902, 3.4874672889709473], [0.29713311791419983, 3.526383399963379, 3.2528607845306396], [-0.29713311791419983, 3.526383399963379, 3.2528607845306396]],
      [[0.29713308811187744, 3.9779715538024902, 3.4874672889709473], [-0.29713311791419983, 3.526383399963379, 3.2528607845306396], [-0.2971331477165222, 3.9779715538024902, 3.487467050552368]],
      [[0.29713311791419983, 3.525461435317993, 3.2546355724334717], [0.29713308811187744, 3.9770495891571045, 3.4892420768737793], [-0.2971331477165222, 3.9770495891571045, 3.4892418384552]],
      [[0.29713311791419983, 3.525461435317993, 3.2546355724334717], [-0.2971331477165222, 3.9770495891571045, 3.4892418384552], [-0.29713311791419983, 3.525461435317993, 3.2546355724334717]]]
Tc, _ = pf_geom.console_patch()
arr['fdel__OH_Console__C'] = np.array(CT).mean(1); arr['app__OH_Console__T'] = np.asarray(Tc, np.float64)
meta['face_del']['OH_Console'] = {'append_mat': 'M_OH_Back', 'note': 'overhead back plate opened behind the pedestal flood pocket'}
meta['info']['OH_Console'] = [4, len(Tc)]
meta['props'] = {'OH_PEDFLOOD_PED_FLOOD_LAMP': {'aim_deg': '15.5', 'motion': 'fixed lens head (2LA006672-00), beam 15.5 deg forward of the face normal'},
                 'OH_PEDFLOOD_Panel': {'oh_tex': '0', 'detail': 'pedestal flood light pocket (v1.46.2): unit 2LA006672-00 recessed; slot atlas region no longer used'}}
# degenerate check
for k in [k for k in arr if k.endswith('__T')]:
    t = arr[k]; a = 0.5 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    meta['info']['minarea_' + k] = float(a.min()); assert a.min() > 1e-13, (k, a.min(), int((a < 1e-13).sum()))
np.savez_compressed(OUT + '.npz', **arr)
meta['npz_md5'] = hashlib.md5(open(OUT + '.npz', 'rb').read()).hexdigest()
json.dump(meta, open(OUT + '.json', 'w'), indent=1)
print('npz', meta['npz_md5'], {k: v for k, v in meta['info'].items() if not k.startswith('minarea')})
