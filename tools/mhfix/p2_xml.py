# DO328JET P2 (2026-11-24): Exterior.xml visibility block for the gear + wheel wells (hidden with the gear fully up = doors shut) and the
# service-bay interiors (hidden while their door / panel is shut).  Inserts ONE marked block before </Behaviors>; refuses if the marker is
# already there or a node is missing from the exported glTF.  Every node of a gear subtree gets its own component (doors excluded).
#   python p2_xml.py <Exterior.xml in> <exported Exterior.gltf> <Exterior.xml out> <report.json>
import sys, json, re
XI, GL, XO, REP = sys.argv[1:5]
MARK = 'v1.99MH P2 visibility'
G = json.load(open(GL, encoding='utf-8')); N = G['nodes']; names = [n.get('name', '') for n in N]
kids = {i: n.get('children', []) for i, n in enumerate(N)}
def subtree(name):
    i = names.index(name); out = []; st = [i]
    while st:
        j = st.pop(); out.append(names[j]); st += kids[j]
    return out
DOOR = re.compile(r'(MLG|NLG)_.*Door(Lower|Middle|Upper|_)|NLG_(Front|Rear)Door_[LR]$')
GEAR = {'L': ('(A:CONTACT POINT POSITION:1, percent) 0 &gt;', ['MLG_Leg_L', 'MLG_SideStrutUpper_L', 'MLG_ActuatorCyl_L'], ['mlg_l_']),
        'R': ('(A:CONTACT POINT POSITION:2, percent) 0 &gt;', ['MLG_Leg_R', 'MLG_SideStrutUpper_R', 'MLG_ActuatorCyl_R'], ['mlg_r_']),
        'N': ('(A:CONTACT POINT POSITION:0, percent) 0 &gt;', ['NLG_Leg', 'NLG_DragStrutUpper', 'NLG_SplitLever_L', 'NLG_SplitLever_R'], ['nlg_'])}
BAYS = {'bay_hyd_a': ('(L:DO328_DOOR_HYD_A, number) 0 &gt;', ['BAY_HydA_StrutBody', 'BAY_HydA_StrutRod']),
        'bay_hyd_b': ('(L:DO328_DOOR_HYD_B, number) 0 &gt;', ['BAY_HydB_StrutBody', 'BAY_HydB_StrutRod']),
        'bay_o2': ('(L:DO328_DOOR_O2_BOTTLE, number) 0 &gt; (L:DO328_DOOR_O2_SERVICE, number) 0 &gt; or', []),
        'bay_brake': ('(L:DO328_PANEL_BRAKE_BAY, number) 0 &gt;', []),
        'bay_lpair': ('(L:DO328_DOOR_LP_AIR, number) 0 &gt;', [])}
def comp(node, code):
    return ('\t\t<Component ID="%s_MHVis" Node="%s">\n\t\t\t<Visibility>\n\t\t\t\t<Parameter>\n\t\t\t\t\t<Code>%s</Code>\n\t\t\t\t</Parameter>\n'
            '\t\t\t</Visibility>\n\t\t</Component>\n' % (node, node, code))
R = {'gear': {}, 'bays': {}, 'problems': []}
blk = ['\t\t<!-- ===== %s (mesh-health sweep P2, the author 2026-11-24 "You can go for P1-P4"): gear legs / wheels / wells drawn only while the\n'
       '\t\t     gear is not fully up (fully up = all gear doors shut, checked at export); service-bay interiors only while their door is open\n'
       '\t\t     (brake bay: L:DO328_PANEL_BRAKE_BAY, the screwed panel never comes off today). Jambs / seams stay in bays_NN. ===== -->\n' % MARK]
for k, (code, tops, chunk_pfx) in GEAR.items():
    ns = []
    for t in tops:
        if t not in names: R['problems'].append('missing node ' + t); continue
        ns += [n for n in subtree(t) if not DOOR.search(n)]
    ch = [n for n in names if any(n.startswith(p) and re.fullmatch(re.escape(p) + r'\d\d', n) for p in chunk_pfx)]
    if not ch: R['problems'].append('no well chunk for %s' % k)
    ns = sorted(set(ns)) + ch
    R['gear'][k] = ns
    blk.append('\t\t<!-- gear %s -->\n' % {'L': 'LH main', 'R': 'RH main', 'N': 'nose'}[k]); blk += [comp(n, code) for n in ns]
for g, (code, extra) in BAYS.items():
    ch = [n for n in names if re.fullmatch(re.escape(g) + r'_\d\d', n)]
    if not ch: R['problems'].append('no chunk for ' + g)
    for e in extra:
        if e not in names: R['problems'].append('missing node ' + e)
    ns = ch + [e for e in extra if e in names]; R['bays'][g] = ns
    blk.append('\t\t<!-- %s -->\n' % g); blk += [comp(n, code) for n in ns]
X = open(XI, encoding='utf-8', newline='').read(); NL = '\r\n' if '\r\n' in X else '\n'; R['newline'] = repr(NL)
if MARK in X: R['problems'].append('marker already in the xml')
if X.count('</Behaviors>') != 1: R['problems'].append('</Behaviors> count %d' % X.count('</Behaviors>'))
R['components'] = sum(len(v) for v in R['gear'].values()) + sum(len(v) for v in R['bays'].values())
if not R['problems']:
    i = X.index('\t</Behaviors>') if '\t</Behaviors>' in X else X.index('</Behaviors>')
    Y = X[:i] + ''.join(blk).replace('\n', NL) + X[i:]
    open(XO, 'w', encoding='utf-8', newline='').write(Y); R['ok'] = True; R['bytes'] = [len(X), len(Y)]
else:
    R['ok'] = False
json.dump(R, open(REP, 'w'), indent=1); print('P2_XML', R['ok'], R['components'], R['problems'][:5])
