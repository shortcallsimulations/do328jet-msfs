# r13 cloud builders (2026-10-22) - reference copies
Ran in the Cowork cloud workspace (/home/claude/do328/r13, /home/claude/do328/pm); paths inside are cloud paths.
- Inputs: geometry dumps from the main file cb6c8b3d (_dump_r13.json bbox dump, _dump_r13b_*.json.gz full objects, _dump_r13c_sill.json.gz),
  UHQ photo camera (pm/cams.py 'uhq'), photo measurements (glasstop_res.py, photo_rail_edges / post_edges via ray casts _rc_*.py on the device).
- item2_apply.py: windshield head lip / centre-post flare / windshield seal (projected glass-plane compression + seal raise, halving fold repair).
- item3_apply.py: side-window forward edge shift along the glass, tanh profile, Laplacian fold repair (APost, seals, frame, sill, vents, liner).
- rail13.py: new visor rails (same section as apost2/rail_build.py C2), path from the photo, seated on the modified support.
- chk_item2.py / chk_item3.py / railcheck.py: photo-vs-model checks through the solved camera; foldchk.py: flipped-face check.
- Output: r13d_data.json (tools/ck/pm), applied by tools/ck/pm/_r13_apply.py -> DO328JET_Exterior_r13d_tmp.blend -> swapped into main (a99d54fc).
- plumb.py / refit.py: UHQ distortion checks (rails and A-post edges are straight with k1 ~ 0; see claude/r13_items123_status.md).
