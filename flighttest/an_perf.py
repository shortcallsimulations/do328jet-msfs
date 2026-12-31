# DevMode 'Debug Aircraft Flight Performance' export -> CL / CD summary per configuration (and the flap increment over config 0).
# usage: python3 an_perf.py <perf.cfg> [clean_config_index=0]
import re, sys
s = open(sys.argv[1], encoding='utf-8', errors='replace').read(); ref = int(sys.argv[2]) if len(sys.argv) > 2 else 0
C = {}
for blk in re.split(r'\n(?=\[)', s):
    m = re.match(r'\[AIRCRAFT_CONFIGURATION\.(\d+)\]', blk)
    if not m: continue
    tab = lambda key: re.search(key + r' = [^:]*:([^:]*)::([^:]*):', blk)
    cl, cd = tab('CL_table_by_Mach_and_AoA'), tab('CD_table_by_Mach_and_AoA')
    aoa = [float(x) for x in cl.group(1).split(',')]
    C[int(m.group(1))] = dict(gear=re.search(r'landing_gear_state = (\d)', blk).group(1), wing=re.search(r'wing_configuration_ID = (\d+)', blk).group(1),
                              cl=[float(x) for x in cl.group(2).split(',')], cd=[float(x) for x in cd.group(2).split(',')],
                              stall=re.search(r'stall_AoA_table_by_Mach = [^:]*::\s*([\d.\-]+)', blk).group(1))
at = lambda c, a: c[aoa.index(float(a))] if float(a) in aoa else None
for k, c in sorted(C.items()):
    l = c['cl']; i = max(range(len(l)), key=lambda j: l[j])
    cl25 = (at(l, 2) + at(l, 3)) / 2
    print(f"cfg{k} gear {c['gear']} wing {c['wing']}: CL(0) {at(l, 0):.3f}  slope 0-4 {(at(l, 4) - at(l, 0)) / 4:.4f}/deg  CL(2.5) {cl25:.3f}  "
          f"CLmax {l[i]:.3f} at {aoa[i]:.0f} deg (stall AoA {c['stall']})  CD(0) {at(c['cd'], 0):.4f}")
    if k != ref and ref in C:
        print('    dCL ' + ' '.join(f'{aoa[j]:.0f}:{l[j] - C[ref]["cl"][j]:+.2f}' for j in range(0, 18, 2)))
