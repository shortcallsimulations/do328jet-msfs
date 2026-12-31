# Interior window frame rebuild (A-posts, side window surrounds, windshield surrounds) - DEPLOYED as v0.80

**2026-10-17.** the author (after the post-foot cleanup sheet): "Try for the smoother post foot and keep using those reference images. It might help to rebuild the entire interior window frame", then "Ignore foot that was a typo lol" (= make the whole A-post smooth) and "Perfect" on the plan (whole post as one clean column + rebuild the frame around both windows).
On the review sheets: "Deploy looks much better for now" -> applied (wf_load.py APPLY=True), saved, exported, LODs rebuilt, deployed and committed as v0.80 (ref.md item 125, test card `flighttest/v0.80_cockpit.md`). pf_clean_v1 (earlier post-foot cleanup, never applied) is superseded; its review copies were dropped before saving.

## Reference photos (local only, never committed)
- `front_blue_hires.jpg` = the `blue` camera already in rend_sw.py (both posts).
- `capt_side_day.jpg` (the author's photo 2): new camera solved from 15 points (FGP knobs, MFD_L / EICAS glass corners), rms 2.7 px:
  C (0.0184, 4.5239, 2.7111), f 469.07 @ 614x409, R rows in `_wf_rend` calls (see wf_build/notes). Pedestal CDU / RMU land within a few px.
- `front_blue_runway.jpg` (photo 3) ~ same viewpoint as blue; `lh_side_brown_high.jpg` (photo 1) used qualitatively (side window sill).
- Measured on the blue photo at the post mid-height (row 200): model face 63 px vs photo 68, side-window reveal strip 16 vs 20 px; whole post sits ~10 px further out in the render (camera focal error at the image edge, both posts symmetric) -> footprint kept (it is set by the exterior glass / skin post).

## What the review build does (both sides, RH = mirror)
1. `CKPT_WFAPost_<s>` (M_CkLiner): A-post lining as one lofted column along the windshield outboard edge (axis a = (-0.397, 0.495, 0.774)): flat face parallel to the windshield 44.5 mm in front of the glass, from the windshield frame's lip (p -0.027) to the side-window frame's lip (p 0.0495); continues straight down past the glareshield rail into the side console top (ZB 2.675, lower part eases 7 mm forward so it clears the sidewall lining); top runs up into the ceiling lining and tucks behind it at 3.30. Below the glass base it has its own inboard wall (rail end runs into it).
2. `CKPT_WFSideWin_<s>` + `CKPT_WFSideWinSeal_<s>`: closed molded surround round the side window: seal bead on the glass, reveal from 6 mm inside the skin edge (4 mm draft) to the lining depth + 4 mm (~55-60 mm; 44.5 mm along the post), 8 mm lip, 30 mm flange over the lining, tuck behind it. Along the forward edge the flange is dropped and the post face takes over at the lip (one molding, rounded forward-top / forward-bottom corners).
3. `CKPT_WFWindshield_<s>` + `CKPT_WFWindshieldSeal_<s>`: same profile along the windshield inboard edge (flange runs to the centre line = centre post face), top edge and outboard edge (post side, flange handed to the post face). Bottom edge (glareshield) unchanged.
4. Removed / hidden in the review: CKPT_PostFlange_L/R (hidden), CKPT_Reveal_SideWin_L/R + CKPT_Seal_SideWin_L/R (hidden, replaced), CKPT_Reveal_Windshield_L/R + Seal_Windshield_L/R faces above WL 2.86 (bottom edge under the glareshield kept), CKPT_Liner: 51 faces (old faces lying on the new frame within 3 mm and parallel - the liner's own window-edge reveal, e.g. one 40-gon along the side window aft edge - plus 2 foot shards).
- Checks: no new vertex outside the fuselage skin (local-normal ray test; windshield corners <= 4 mm into the skin post, inside it); z-fight scan (new faces within 1.2 mm and parallel to the liner): side window 0, post 11 (buried bottom / tuck crossing), windshield ~75 at the centre-post bottom under the glareshield lip.

## Files
- Device: `blender/tools/ck/wf_load.py` (review loader, rules: remove by frame box, 'near' surfaces, hide), `blender/tools/ck/wf_mesh.json` (LH meshes + rules), `_wf_rend.py` (render runner, TAG/CAMS/AFTER), `_wf_finalcams.json`, survey dumps `_wf_s1.._wf_s5.json`.
- Builders (cloud numpy, copied to `blender/tools/ck/wf_build/`): geo.py, wf_post.py (+ wf_params.json), wf_surround.py, wf_ws.py, assemble.py, skin checks, intermediate npy/json (side window outline L0 / normals / skin edge, windshield outline).
- Renders `blender/review/wf_v080/*_{n1 (now), f6 (rebuilt)}_mat.png`; sheets (local, contain photo crops): `/mnt/user-data/outputs/wf_review/wf1_photos.jpg`, `wf2_pilot_eye.jpg`, `wf3_details.jpg`.

## Applied / deployed (v0.80)
- wf_load.py APPLY=True: new parts CKPT_WFAPost / WFSideWin / WFSideWinSeal / WFWindshield / WFWindshieldSeal _L/_R in INT_Cockpit; edited meshes swapped (old `<mesh>_pre_wf`, fake users); retired parts hide_render + prop `wf_retired` (the exporter skips hide_render objects); guard `CKPT_Liner['wf_applied']`. Applied renders identical to the review renders.
- Saved `Model\DO328JET_Exterior.blend`; previous file `Model\DO328JET_Exterior_pre_wf.blend` (= v0.79).
- Export `blender/_export_v080` (271 s, no warnings): exterior byte-identical (not redeployed); interior 1358 nodes / 626 anims / 401 materials, 1,471,086 verts (+29,860). LODs: 203,265 of 1,738,162 tris seen; LOD01-04 149,953 / 29,973 / 4,999 / 912 verts.
- Deployed Interior .gltf d6386278 / .bin ed0d5b64 + LOD01-04 (md5 verified on the device); previous files `blender/_deploy_v080_backup`. Build All + full sim restart.

## Known small things
- Looking straight up at the post top, the windshield top frame butts into the post with a small step; side console front corner beside the post bottom is the existing part.
