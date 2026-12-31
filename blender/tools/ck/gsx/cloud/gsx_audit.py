"""GSX profile audit (v1.19 model): current vs proposed GSX points, checked against the measured model (measure.json).

Frames
  model : BL (+left), STA (aft +), WL (up), metres
  GSX   : x = -BL (right +), y = STA_REF - STA (forward +), z = WL - WL_REF
  WL_REF = 2.27: the author's 3D-editor fit of the main door (z -0.54) taken as sitting on the sill (WL 1.73).  The profile header says
  2.30 (GPU / fuel were written with it) - 3 cm; using 2.27 errs towards feet slightly above the treads rather than in them.
  Baggage door: GSX z goes to the loading sill (BAG_DoorSill top face WL 1.793, measured live), not the skin bottom (1.6626).
Run: python3 -I gsx_audit.py measure.json  -> prints the tables, writes audit.json
"""
import json, sys

STA_REF, WL_REF, GROUND = 9.887, 2.27, 0.53
SILL = {'DOOR_Main_L': 1.73, 'DOOR_Service_R': 1.7306, 'DOOR_Baggage_L': 1.793}

m = json.load(open(sys.argv[1]))
st = m['stairs_open']
treads = []                                  # (BL0, BL1, WL top) for each walking surface, top to bottom
for lv in st['DOOR_MainStairs_L']['up_levels']:
    if lv['n'] >= 60 and lv['BL'][1] - lv['BL'][0] > 0.2:
        treads.append((lv['BL'][0], lv['BL'][1], lv['WL']))
fl = [lv for lv in st['DOOR_MainFlipStep_L']['up_levels'] if lv['WL'] == 0.91][0]
treads.append((fl['BL'][0], fl['BL'][1], fl['WL']))
treads.sort(key=lambda t: -t[2])
names = ['tread 1', 'tread 2', 'tread 3', 'tread 4', 'flip step']


def to_model(x, y, z):
    return -x, STA_REF - y, z + WL_REF


def to_gsx(BL, STA, WL):
    return round(-BL, 3), round(STA_REF - STA, 3), round(WL - WL_REF, 3)


def stair_dev(s):
    """foot height along the GSX straight line minus the tread top, at each tread centre (m)."""
    a = to_model(*s[:3]); b = to_model(*s[3:])
    out = []
    for nm, (b0, b1, wl) in zip(names, treads):
        c = 0.5 * (b0 + b1)
        if not (min(a[0], b[0]) <= c <= max(a[0], b[0])):
            out.append((nm, c, wl, None)); continue
        t = (c - a[0]) / (b[0] - a[0])
        out.append((nm, c, wl, round(a[2] + t * (b[2] - a[2]) - wl, 3)))
    return a, b, out


cur = dict(exit1=(-1.075, 4.406, -0.54), stair=(-1.702, 4.407, -0.74, -2.436, 4.411, -1.471),
           service1=(1.20, -4.219, -0.49), cargo1=(-1.19, -5.913, -0.62))
# proposed stair: start on the threshold where the tread-centre line meets the sill, end where that line meets the ground
# (tread-centre line WL = 1.56 - 0.565 (BL - 1.257): BL 1.00 -> WL 1.72, WL 0.53 -> BL 3.08)
new = dict(exit1=cur['exit1'],
           stair=to_gsx(1.00, 5.48, 1.72) + to_gsx(3.08, 5.48, GROUND),
           service1=(1.20, -4.219, round(SILL['DOOR_Service_R'] - WL_REF, 2)),
           cargo1=(-1.19, -5.913, round(SILL['DOOR_Baggage_L'] - WL_REF, 2)))
new['stair'] = tuple(round(v, 2) if i in (2, 5) else v for i, v in enumerate(new['stair']))

doors = m['doors']
rep = {'treads': treads, 'current': {}, 'proposed': {}}
for tag, P in (('current', cur), ('proposed', new)):
    a, b, dev = stair_dev(P['stair'])
    rep[tag]['stair'] = {'gsx': P['stair'], 'start_model': [round(v, 3) for v in a], 'end_model': [round(v, 3) for v in b],
                         'end_above_ground': round(b[2] - GROUND, 3),
                         'slope_deg': round(__import__('math').degrees(__import__('math').atan2(a[2] - b[2], b[0] - a[0])), 1),
                         'tread_dev': dev}
    for k, door in (('exit1', 'DOOR_Main_L'), ('service1', 'DOOR_Service_R'), ('cargo1', 'DOOR_Baggage_L')):
        BL, STA, WL = to_model(*P[k])
        d = doors[door]
        rep[tag][k] = {'gsx': P[k], 'model': [round(BL, 3), round(STA, 3), round(WL, 3)],
                       'sill_WL': SILL[door], 'above_sill': round(WL - SILL[door], 3),
                       'STA_mid': d['STA_mid'], 'dSTA': round(STA - d['STA_mid'], 3),
                       'door_BL_out': max(abs(v) for v in d['bbox_BL'])}
json.dump(rep, open('audit.json', 'w'), indent=1)
for tag in ('current', 'proposed'):
    r = rep[tag]
    print('==', tag)
    for k in ('exit1', 'service1', 'cargo1'):
        print('  %-8s gsx %s -> BL %.3f STA %.3f WL %.3f | sill %.4f above %+.3f | dSTA %+.3f | door max BL %.3f'
              % ((k, r[k]['gsx']) + tuple(r[k]['model']) + (r[k]['sill_WL'], r[k]['above_sill'], r[k]['dSTA'], r[k]['door_BL_out'])))
    s = r['stair']
    print('  stair gsx %s\n    start BL/STA/WL %s  end %s  end above ground %+.3f  slope %.1f deg'
          % (s['gsx'], s['start_model'], s['end_model'], s['end_above_ground'], s['slope_deg']))
    for nm, c, wl, dv in s['tread_dev']:
        print('    %-9s BL %.3f top WL %.2f  foot - tread %s' % (nm, c, wl, 'outside the line' if dv is None else '%+.3f' % dv))
