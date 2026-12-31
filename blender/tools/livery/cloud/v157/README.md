# Cloud texture pipeline used for the v1.57 FUS / Memphis maps (copied from the cloud workspace 2026-11-12)

These scripts ran in the cloud workspace (Linux, numpy / scipy / Pillow), not on the PC. Paths inside them are the cloud paths
(/home/claude/do328/...); they are kept here as the record of how the deployed maps were made.

Chain (v1.57):
1. `dump_sets.py` - per texture set, every exterior triangle from the exported glTF (rest pose): UV, position, normal, node -> set_<K>.npz
   (needs `gltf_io.py`). v1.57 input = the review export _stage\v157\exp_r1.
2. `gd_v157_prep.py` - matches the v1.57 FUS triangles to the pre-gear-door set by (node, UV), duplicate keys handed out in order;
   orders old / new non-door / door triangles; rasterizes at 8K with `rast` (`rast.c`, `gcc -O2 -o rast rast.c`).
3. `gd_fill_r7.py` - default FUS ALBD / COMP / NORM on the v1.57 raster from the pre-gear-door maps (doors filled from the skin round
   each hole, NORM flat under door / seal / corner texels).
4. `ring_redraw.py` - pitot / standby ring redraw (anti-aliased annulus in the skin's tangent plane) on the default ALBD.
5. `gd_bake_r7.py` - Memphis FUS / TAIL / NAC ALBD (keep rules r3: local-centre outward test, envelope test for bays / doors,
   TAIL details + HT root, NAC facing-axis forward of STA 10.35, radome sweep by plane cut). Imports `lv4lib`, `lv4_designs`
   (..\lv4lib.py, ..\lv4_designs.py) and `memphis_bake` (..\memphis_bake.py); `memphis_bake2.py` is the r2 bake it grew from.
Also: `rast_sets.py` (4K raster driver of the first test livery), `compose.py` (TEST GRID diagnostic livery), `mk_fus8k_default.py`
(8K default FUS ALBD upscale used before the gear-door round).
Door UVs: ..\..\ck\v157\door_uv_r5.py (output gd_uv_r5.json, 3.5 MB, kept out of git; the UVs live in the main .blend).
Deployed results: claude/v157_deploy_status.md (project notes).
