# v1.99SQ Exterior.xml: (1) hyd bay A / B interiors also shown while that main gear is not fully up (the author 2026-11-29 "hydraulic
# compartments get hidden so you cant see the gauges through the window. Can we make it where it gets hidden when the gear is up");
# (2) HP air recess: now a real opening in the skin (model v1.99SQ) - always drawn, the old hpair_recess_00 Vis component on the raw
# L:var is removed.   python3 xml_sq.py <in.xml> <out.xml> [--hyd-only]
import sys, re
src, dst = sys.argv[1], sys.argv[2]; hyd_only = '--hyd-only' in sys.argv
t = open(src, 'rb').read().decode('utf-8'); assert '\r\n' in t
n0 = t.count('<Component ')
for bay, var, cp in (('A', 'DO328_DOOR_HYD_A', 1), ('B', 'DO328_DOOR_HYD_B', 2)):
    for node in ('bay_hyd_%s_00' % bay.lower(), 'BAY_Hyd%s_StrutBody' % bay, 'BAY_Hyd%s_StrutRod' % bay):
        old = '<Component ID="%s_MHVis" Node="%s">\r\n\t\t\t<Visibility>\r\n\t\t\t\t<Parameter>\r\n\t\t\t\t\t<Code>(L:%s, number) 0 &gt;</Code>' % (node, node, var)
        new = old.replace('0 &gt;</Code>', '0 &gt; (A:CONTACT POINT POSITION:%d, percent) 0 &gt; or</Code>' % cp)
        assert t.count(old) == 1, node
        t = t.replace(old, new)
old = '\t\t<!-- bay_hyd_a -->\r\n'
assert t.count(old) == 1
t = t.replace(old, '\t\t<!-- v1.99SQ (the author 2026-11-29): hyd bays A / B also drawn while that main gear is not fully up (contact point 1 = LH, 2 = RH),\r\n'
                   '\t\t     so the gauges show through the door windows on the ground; hidden only with the gear up and the door shut -->\r\n' + old)
if not hyd_only:
    m = re.search(r'\t\t<Component ID="hpair_recess_00_Vis" Node="hpair_recess_00">\r\n.*?</Component>\r\n', t, re.S)
    assert m and m.group(0).count('<Component ') == 1 and 'DO328_DOOR_EXT_AIR, number) 2 &gt;' in m.group(0)
    t = t[:m.start()] + ('\t\t<!-- v1.99SQ (the author 2026-11-29 "Real recess"): the HP air recess is a real opening in the tail-cone skin with the connector\r\n'
                         '\t\t     inside it (model), so it is always drawn - the door covers it; no visibility on the raw L:var any more -->\r\n') + t[m.end():]
    old = 'the opening / HP connector behind the door while the door is open -->'
    assert t.count(old) == 1
n1 = t.count('<Component ')
open(dst, 'wb').write(t.encode('utf-8'))
print('components', n0, '->', n1)
