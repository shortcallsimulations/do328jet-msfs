# DO328JET v1.66 / v1.67 Exterior.xml from the deployed one (5dacab28):
#  v1.66: <LODS> = LOD00 + DO328JET_Exterior_LOD01-06 (minSize = the SDK vertex-count curve's Ultra value for each LOD, rounded down;
#         the sim raises each to its own curve on lower settings).  Nothing else changes.
#  v1.67: v1.66 + walkaround click spots: the doors / panels themselves are clickable from outside (ASOBO_GT_MouseRect on their own
#         nodes): passenger, service and baggage doors + their handles and both Type III exits (the sim's exits, animated, the same
#         K:OPEN / CLOSE_AIRCRAFT_DOORS the GSX logic uses), external power and refuel doors, and the maintenance panels (cowls, oil doors,
#         hydraulic bays, oxygen doors: the EFB maintenance command L:vars, so the systems' interlocks and travel times apply).
import re, sys, json
src, out166, out167, plan = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
x = open(src, encoding='utf-8', newline='').read(); nl = '\r\n' if '\r\n' in x else '\n'
P = json.load(open(plan)); ult = P['curve_ultra']
names = ['LOD00', 'LOD01', 'LOD02', 'LOD03', 'LOD04', 'LOD05', 'LOD06']
ms = {n: int(ult[n]) for n in names}; ms['LOD06'] = 0
lods = ['\t\t<LOD minSize="%d" ModelFile="%s"/>' % (ms[n], 'DO328JET_Exterior.gltf' if n == 'LOD00' else 'DO328JET_Exterior_%s.gltf' % n) for n in names]
old = '\t\t<LOD minSize="0" ModelFile="DO328JET_Exterior.gltf"/>'
assert x.count(old) == 1
x166 = x.replace(old, nl.join(lods))
def ip(i, lvar):   # sim exit i (0-based interactive point), open / close animated; an EFB / GSX override L:var is cleared on close
    return ('(A:SIM ON GROUND, bool) if{ (A:INTERACTIVE POINT OPEN:%d, percent) (%s, number) max 50 &gt; if{ %d (&gt;K:CLOSE_AIRCRAFT_DOORS) '
            '0 (&gt;%s, number) } els{ %d (&gt;K:OPEN_AIRCRAFT_DOORS) } }') % (i, lvar, i + 1, lvar, i + 1)
def mx(cmd):       # maintenance panel command (EFB Ground > Maintenance), toggled
    return '(%s, number) 0.5 &lt; (&gt;%s, number)' % (cmd, cmd)
CLICK = [('DOOR_Main_L', ip(0, 'L:DO328_DOOR_MAIN'), 'passenger door'), ('DOOR_MainHandleLever_L', ip(0, 'L:DO328_DOOR_MAIN'), 'passenger door handle'),
         ('DOOR_Service_R', ip(1, 'L:DO328_DOOR_SERVICE'), 'service door'), ('DOOR_ServiceHandleLever_R', ip(1, 'L:DO328_DOOR_SERVICE'), 'service door handle'),
         ('DOOR_Baggage_L', ip(2, 'L:DO328_DOOR_BAGGAGE'), 'baggage door'), ('DOOR_BaggageHandleLever_L', ip(2, 'L:DO328_DOOR_BAGGAGE'), 'baggage door handle'),
         ('HATCH_TypeIII_L', ip(3, 'L:DO328_EXIT_L'), 'LH Type III exit'), ('HATCH_TypeIII_R', ip(4, 'L:DO328_EXIT_R'), 'RH Type III exit'),
         ('DOOR_Refuel_R', ip(6, 'L:DO328_DOOR_REFUEL'), 'pressure refuel panel'), ('FUS_ExtPwrDoor', ip(7, 'L:DO328_DOOR_EXTPWR'), 'external power door'),
         ('NAC_CowlDoorL_L', mx('L:DO328_MX_COWL_L'), 'LH engine cowl'), ('NAC_CowlDoorR_L', mx('L:DO328_MX_COWL_L'), 'LH engine cowl'),
         ('NAC_CowlDoorL_R', mx('L:DO328_MX_COWL_R'), 'RH engine cowl'), ('NAC_CowlDoorR_R', mx('L:DO328_MX_COWL_R'), 'RH engine cowl'),
         ('NAC_OilDoor_L', mx('L:DO328_MX_OIL_L'), 'LH oil door'), ('NAC_OilDoor_R', mx('L:DO328_MX_OIL_R'), 'RH oil door'),
         ('DOOR_HydA_L', mx('L:DO328_MX_HYD_A'), 'hydraulic bay A'), ('DOOR_HydB_R', mx('L:DO328_MX_HYD_B'), 'hydraulic bay B'),
         ('DOOR_O2Bottle_R', mx('L:DO328_MX_O2_BOTTLE'), 'oxygen bottle door'), ('DOOR_O2Service_R', mx('L:DO328_MX_O2_SERVICE'), 'oxygen service door')]
comp = ['\t\t<!-- v1.67 walkaround: doors and panels clickable from outside (their own meshes) -->']
for node, code, note in CLICK:
    comp += ['\t\t<!-- %s -->' % note, '\t\t<Component ID="WALK_%s" Node="%s">' % (node, node), '\t\t\t<UseTemplate Name="ASOBO_GT_MouseRect">',
             '\t\t\t\t<NODE_ID>%s</NODE_ID>' % node, '\t\t\t\t<CURSOR>Hand</CURSOR>', '\t\t\t\t<MOUSEFLAGS>LeftSingle</MOUSEFLAGS>',
             '\t\t\t\t<CALLBACKCODE>%s</CALLBACKCODE>' % code, '\t\t\t</UseTemplate>', '\t\t</Component>']
assert x166.count('\t</Behaviors>') == 1
x167 = x166.replace('\t</Behaviors>', nl.join(comp) + nl + '\t</Behaviors>')
open(out166, 'w', encoding='utf-8', newline='').write(x166); open(out167, 'w', encoding='utf-8', newline='').write(x167)
print('minSize', ms, 'clicks', len(CLICK))
