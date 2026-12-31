# Nose-shoulder rebuild tools (2026-10-17) - OFFLINE (Python 3 + numpy/scipy), paths point at the cloud workspace /home/claude/do328/ns

Result: nose_surface.json = NS4b (blender/tools/ck/cr/nose_surface_ns4b.json, field _ns4b_field.json); v0.66 kept as nose_surface_v066.json.
Applied in Blender with tools/ck/cr/ns_apply.py (FUS_Body ring nodes + nose parts by the radial field; probes rigid) ->
build_fusquad.py NOSE + INSTALL -> golive_quad_fuselage.py.  Doc: project claude/cockpit_rebuild_status.md.

- geo.py       landmarks (glazing corners, cabin windows, inlet, gear, wing / HT tips), pinhole + k1 camera, solver
- cams/*.json  solved photo cameras (p1 Denver Air 3/4, p2 white 328JET, p4 BA high, p6 ADAC; p10 / p11 not reliable)
               - the reference photos themselves are NOT in the repo (reference only, never committed)
- surf.py      nose rings -> grid, normals, silhouette tangent points;  trace.py / silcmp.py photo outline vs model per image row
- bump.py      parametric cheek bump + convexify;  fitbump*.py fit to silhouettes (sil_now.json);  herm.py / fitherm.py (tried, dropped)
- smoothdr.py  Gaussian smoothing of the radial change field;  ns4.py final field: x1.35 smoothed NS1 field, x1.1, C1 taper over
               24 deg from the continuous windshield-land / side-window-band edge (TAPER env); writes nose_surface_ns4.json + _ns4_field.json
- clear.py     interior margins (PFD / panel / DU-case points vs the inner skin)

## NS5 (2026-10-21) - the dip ahead of the windshields (ref.md item 145)
NS4b left a trough + a crease ahead of both windshields (its raise was tapered to 0 at the fixed windshield land).
- ns5.py       per buttock line QP on the NS4b height field (concave up to the frame knuckle, C1 ahead, lowering limited by the cockpit
               clearance survey blender/tools/ck/nd/_nd_clear.py -> _nd_clear.json); run: XMIN=0.05 LAM=10 python3 ns5.py 35 3 25 0.55 ns5
               -> nose_surface_ns5.json (now blender/nose_surface.json) + _ns5_field.json (R0 = NS4b, R1 = NS5)
- ns5_eval.py  slope / trough / ridge numbers per buttock line;  plotlines.py slope plots;  hshade.py hill-shaded top view
- applied as a displacement of the built shells (tools/ck/nd/_nd5_apply.py), NOT through build_fusquad (keeps the UV map)
