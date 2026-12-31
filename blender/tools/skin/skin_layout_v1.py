# DO328JET fuselage skin layout survey v1 (2026-10-21) -> skin_layout_v1.json
# Coordinates: STA mm (model y*1000), polar angle th in degrees about the section centre zc(STA) of the model skin
# (0 = crown, 90 = LH side level with zc, 180 = keel); LH side measured, RH = mirror unless noted.
# Sources: 'drawing' = TMJ-Structures / Nose.png stations; 'photo' = stripped test-article fuselage photos p13 (LH, 1.5 mm/px unwrap,
# camera solved on 4 windows + door + cockpit glazing, window rms 1-2 px) and p3 (LH full length, ~4-10 mm/px); 'estimated' = assumption.
import json, sys
sys.path.insert(0, '/home/claude/do328/skin/sv')
from fsurf import FR, FR_SRC
L = {'version': 'v1', 'date': '2026-10-21',
     'frame': 'STA mm, th deg about zc(STA) of the model skin (0 crown, 90 LH side, 180 keel); LH measured, RH mirrored unless noted',
     'materials': {'radome': 'STA 1500-2050 composite: no rivets', 'front_fuselage': 'FR1-FR15 chem-milled Al skin, riveted (drawing)',
                   'centre_fuselage': 'FR15-FR45 Al, riveted (drawing)', 'rear_fuselage': 'FR45-FR51 CFRP shell: no rivets, copper mesh (drawing)',
                   'tail_cone': 'front part titanium; end cap blind rivets (drawing)'},
     'frames': [], 'joints': [], 'laps': [], 'stringer_rows': [], 'surrounds': [], 'features': [], 'open': []}
# ---- frames (rivet rows at every frame; each row = one line of rivets on the skin) ----------------------------------------------------
PHOTO_FR = {'FR2': 2265, 'FR3': 2494, 'FR4': 2772, 'FR5': 2975, 'FR6': 3245, 'FR7': 3490, 'FR8': 3797, 'FR9': 4150, 'FR15': 6400,
            'FR16': 6795, 'FR17': 7189, 'FR18': 7590, 'FR22': 9190, 'FR35': 14350}
for k, s in FR.items():
    if k == 'FR1': continue                                 # radome joint ring, not a rivet row on the skin texture
    e = {'id': k, 'sta': round(s, 1), 'src': FR_SRC[k], 'rows': 1}
    if k in PHOTO_FR: e['photo_sta'] = PHOTO_FR[k]; e['src'] += ' + photo row seen'
    if k == 'FR3': e['rows'] = 2; e['note'] = 'double row (2494 / 2510) in p13'
    L['frames'].append(e)
L['open'].append('FR11 drawing 4890 but p13 shows the nearest row at 4832-4850 (door-surround doubler edge or station offset) - kept the drawing')
# ---- circumferential joints (solid skin-panel edges) ----------------------------------------------------------------------------------
L['joints'] += [
    {'id': 'J_FR1', 'kind': 'radome joint', 'sta': 2050, 'th': [0, 180], 'src': 'drawing + model geometry (radome split)'},
    {'id': 'J_FR7', 'kind': 'lap joint', 'sta': 3491.5, 'th': [63, 180], 'src': 'photo p13 (traced 3483-3502) = FR7 drawing',
     'note': 'upper end at the side-window bottom-forward corner; above it the panel edge follows the glazing frame'},
    {'id': 'J_FR10', 'kind': 'lap joint (slanted)', 'src': 'photo p13 traced', 'pts': [[4370, 78.0], [4395, 84.3], [4415, 90.7], [4421, 97.0],
     [4454, 103.3], [4479, 109.7], [4491, 116.1], [4494, 122.5], [4496, 128.8], [4507, 135.1], [4516, 141.5], [4520, 147.9]],
     'note': 'runs from the side-window aft-bottom corner down and slightly aft, between FR10 (4480) and FR10A (4544); below th 148 extrapolate to the keel at ~4525'},
    {'id': 'J_FR15', 'kind': 'section joint', 'sta': 6411, 'th': [40, 180], 'src': 'drawing (front / centre-front) + photo p13 (6400 +-10, th 45-105) + p3'},
    {'id': 'J_FR22', 'kind': 'section joint', 'sta': 9176, 'th': [40, 180], 'src': 'drawing (centre-front / centre-middle) + photo p13 (9183-9224 at the photo edge)'},
    {'id': 'J_FR35', 'kind': 'section joint', 'sta': 14391, 'th': [40, 180], 'src': 'drawing (centre-middle / centre-aft) + photo p3 (~14350, low res)'},
    {'id': 'J_FR45', 'kind': 'section joint (Al -> CFRP rear fuselage)', 'sta': 17976.5, 'th': [0, 180],
     'src': 'drawing; p3 shows a joint ~17750-17850 (far end of the photo, low confidence)'}]
# ---- longitudinal laps -----------------------------------------------------------------------------------------------------------------
L['laps'] += [
    {'id': 'L_NOSE', 'src': 'photo p13 traced (3 rivet rows along it)', 'pts': [[2060, 79.8], [2250, 80.4], [2432, 84.9], [2615, 87.9],
     [2796, 91.4], [2980, 95.3], [3161, 98.9], [3344, 101.6], [3526, 104.0], [3708, 105.5], [3890, 105.7], [4073, 106.8], [4254, 107.0], [4440, 106.6]],
     'note': 'from the radome joint to the FR10 joint; ~constant WL along the nose taper'},
    {'id': 'L_BELT_UP', 'th': 56.25, 'sta': [6411, 14391], 'src': 'photo p13 FR15-FR22 (th 56.25 +-0.5); FR22-FR35 photo p3 low res',
     'note': 'upper edge of the window-belt panel, WL ~3.167 in the cabin barrel'},
    {'id': 'L_BELT_LO', 'th': 109.6, 'sta': [6411, 15200], 'src': 'photo p13 FR15-FR22 (th 109.6 +-0.3); aft part p3 low res',
     'note': 'lower edge of the window-belt panel, WL ~2.098; aft end at the baggage door area (p3) - to confirm'}]
L['open'].append('No lap measured between FR10 and FR15 (main-door panel) - p13 shows none above th 130; the belly below th 130 is not visible in any stripped photo')
L['open'].append('Crown above th ~40 FR9-FR45 is under the front / aft top fairings (model geometry) - no skin lines needed there')
# ---- stringer / panel rivet rows (horizontal dotted rows) ------------------------------------------------------------------------------
L['stringer_rows'] += [
    {'id': 'S_CABIN', 'sta': [6411, 14391], 'th': [44.0, 50.6, 64.0, 71.8, 76.8, 78.4, 83.1, 84.6, 90.4, 96.0, 97.7, 117.2, 122.3],
     'src': 'photo p13 FR15-FR22 (DoG row profile + visual count between windows 1 / 2); repeated to FR35 (estimated)',
     'note': 'pairs 76.8/78.4, 83.1/84.6, 96.0/97.7 = double rows; 64.0 / 90.4 = window-doubler edges; 117 / 122 low confidence (shadowed)'},
    {'id': 'S_NOSE_R0', 'src': 'photo p13', 'pts': [[2490, 44.0], [2700, 44.3], [2900, 44.5]]},
    {'id': 'S_NOSE_R1', 'src': 'photo p13', 'pts': [[2081, 50.9], [2264, 55.5], [2456, 57.8], [2617, 59.4], [2853, 61.4]]},
    {'id': 'S_NOSE_R2', 'src': 'photo p13', 'pts': [[2081, 64.7], [2264, 67.2], [2381, 68.5], [2499, 69.8], [2617, 71.1], [2756, 72.9], [2896, 74.4]]},
    {'id': 'S_FR10_DOOR', 'sta': [4480, 5070], 'th': [39.9, 53.8, 66.2, 77.7, 90.0, 101.6, 111.1, 121.1, 127.8], 'src': 'photo p13 (panel FR10-door)'},
    {'id': 'S_DOOR_FR15', 'sta': [5860, 6411], 'th': [49.8, 56.6, 65.4, 71.7, 84.5, 90.0, 96.8, 109.5], 'src': 'photo p13 (panel door-FR15)'}]
L['open'].append('Nose stringer rows below the nose lap and STA 2900-3490 not traced (water-streak staining in the photo) - fill by continuing R1/R2 and the cabin spacing (estimated)')
# ---- cut-out surrounds ---------------------------------------------------------------------------------------------------------------
L['surrounds'] += [
    {'id': 'SR_WINDOWS', 'applies': 'all cabin windows', 'ring_offset_mm': 22, 'src': 'photo p13 (one rivet ring ~22 mm outside the cut-out)'},
    {'id': 'SR_MAIN_DOOR', 'src': 'photo p13', 'opening_photo': {'sta': [5070, 5833], 'th': [39.1, 131.8]},
     'rows_sta': [4833, 5042, 5867, 6017], 'note': 'vertical surround rows fwd / aft of the opening; model cut STA 5100-5860 (photo 3 cm fwd = camera error level)'},
    {'id': 'SR_TYPEIII_L', 'src': 'photo p3 (low res)', 'note': 'opening visible, surround rows not resolved - use window-ring style offset 30 mm (estimated)'},
    {'id': 'SR_BAGGAGE_L', 'src': 'photo p3 (low res)', 'note': 'opening visible, surround rows not resolved (estimated)'}]
# ---- small features seen on the skin (positions from the p13 unwrap) ------------------------------------------------------------------
L['features'] += [
    {'id': 'F_GRILLE_4660', 'kind': 'rectangular louvred grille ~150 x 75 mm', 'sta': 4660, 'th': 88.7, 'src': 'photo p13 + p3', 'model': 'not modelled - check'},
    {'id': 'F_PORT_6122', 'kind': 'round port with ring ~60 mm', 'sta': 6122, 'th': 103.0, 'src': 'photo p13 + p3', 'model': 'not modelled - check'},
    {'id': 'F_PLATE_EXTPWR', 'kind': 'ext power door plate (4 fasteners)', 'sta': [3835, 4135], 'th': [113, 120], 'src': 'photo p13', 'model': 'FUS_ExtPwrDoor (matches)'},
    {'id': 'F_ROUND_3647', 'kind': 'round opening ~170 mm', 'sta': 3647, 'th': 80.1, 'src': 'photo p13', 'model': 'FUS_DocHatch area (ours rectangular) - test article differs?'},
    {'id': 'F_VENT_3343', 'kind': 'small flush vent ~40 x 20 mm', 'sta': 3343, 'th': 95.5, 'src': 'photo p13'},
    {'id': 'F_VENT_3140', 'kind': 'small flush vent ~40 x 20 mm', 'sta': 3140, 'th': 113.8, 'src': 'photo p13'},
    {'id': 'F_HOLE_3380', 'kind': 'round hole ~25 mm (static port?) + 2 small dots', 'sta': 3380, 'th': 82.6, 'src': 'photo p13'},
    {'id': 'F_OVAL_3080', 'kind': 'oval plate ~180 x 120 mm', 'sta': 3080, 'th': 130.0, 'src': 'photo p13'},
    {'id': 'F_HOLE_2660', 'kind': 'round opening ~40 mm, top side', 'sta': 2660, 'th': 39.3, 'src': 'photo p13'}]
L['open'].append('RH side: no stripped photo; mirrored from LH - RH doors (service door R2, Type III R fwd) need their own surrounds')
L['open'].append('Belly below th ~130 and the MLG-fairing skin (FR20-FR32, model FUS_BellyQuad): no photo lines')
json.dump(L, open('/home/claude/do328/skin/sv/skin_layout_v1.json', 'w'), indent=1)
print('frames', len(L['frames']), 'joints', len(L['joints']), 'laps', len(L['laps']), 'rows', len(L['stringer_rows']), 'features', len(L['features']))
