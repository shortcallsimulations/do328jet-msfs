p = 'msfs_export_v111.py'; s = open(p, encoding='utf-8').read()
old = "# parts ride on follower nodes; clips wing_flex_l / wing_flex_r (50 = as modelled, 0 / 100 = tip -/+ FLEX['d_max']).\n"
assert old in s
s = s.replace(old, old + "# v1.11 boot inflation (in flex_wire): de-icer boots in their own groups wboot / tboot, skinned to scale-about-the-LE joints\n"
              "# (children of the flex station joints on the wing); clips boot_1 .. boot_5 = the F-IR p15 boot groups (0 deflated, 100 inflated).\n", 1)
old = "    if g in ('misc', 'details') and FLEX_WINGSIDE.match(o.name): g = 'wing'      # v1.10: wing-side static parts bend with the wing\n"
assert old in s
s = s.replace(old, "    if o.name.startswith('WING_DeiceBoot_'): return 'wboot'                     # v1.11: boots inflate (flex_wire) - own groups\n"
              "    if o.name.startswith('EMP_DeiceBoot_'): return 'tboot'\n" + old, 1)
old = "FLEX_SKINPART = re.compile(r'^WING_(Flap|SpoilerGndIn|SpoilerGndOut)_[LR]$')\n"
assert old in s
s = s.replace(old, old + open('boot_defs.py', encoding='utf-8').read(), 1)
old = "    # --- clips\n    T = np.array([f / 24.0 for f in range(101)], dtype='<f4'); tin = _bin_put(g, path, T, 5126, 'SCALAR', True)\n"
assert s.count(old) == 1
s = s.replace(old, open('boot_body.py', encoding='utf-8').read() + "    # --- clips\n", 1)
open(p, 'w', encoding='utf-8', newline='').write(s)
print('patched')
