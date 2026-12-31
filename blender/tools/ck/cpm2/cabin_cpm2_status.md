# Cabin fix batch cpm2 (2026-10-24) - BUILT IN A COPY, REVIEW SHEETS SENT; awaiting the author's OK + "deploy"

the author on round-1 sheets 28a-c: "Seats carpet service panel and windows sound good! Yes for navy and yeah I think near white/egg shell
looking color for the sidewalls". Main file untouched (b0a63573, v1.13).

## Build (device tools/ck/cpm2)
- `_cpm2_build.py` (b542 md5 37828701): `blender -b <main> --python _cpm2_build.py -- <out.blend> <result.json> [colours,seats,psu,bezels]`,
  runs on the main in background, saves a COPY (D:\do328_work\blend\DO328JET_Exterior_cpm2_tmp.blend, r4 out md5 fe3350f2).
- `_cpm2_shade_rend.py`: closes every CAB_Shade_* (anim_keys[2] about local X) then runs tools/ck/cab/_cab_rend_bg.py.
- Views: cab_cpm2_views.json (cpm1 cameras; p45 now top = aft, 25 cm under the RH row-5 unit; close-ups s_front_L/R, s_rear_L,
  psu_obl, win_obl, h_row1_L/R; lit twins hidden: CAB_PSU_RdgLit / CallLit / LitNS / LitFSB), cab_cpm2_shade.json.
- Runs: _cpm2_r1..r4.bat, logs / results D:\do328_work\cpm2, renders D:\do328_work\review\cpm2\rN, JPEGs blender\review\_jpg\cpm2\rN.
- Cloud: /home/claude/do328/cpm2 (views_cpm2.py, sheets/sheets_cpm2.py + cap_r4.json).

## Changes
- colours: M_CabFloor navy lin(28,36,72) rough 0.92; M_CabSidePanel egg-shell lin(238,233,220); M_CabLiner (dado + ceiling, service door
  lining, Type III trims) lighter egg-shell lin(243,240,232); M_WinBezel lin(242,238,228).
- seats v3 (ME_SeatSingle / Double / SingleBox / Single_L11 / Double_R01): sculpted back (headrest bulge 26 mm above a seam dipping at
  the sides, bolsters 20 mm outside V seams, lumbar 12 mm, top rolls 25 mm forward, back 12 mm thicker), thick cushion with rolled front;
  seams = closed beads ray-cast onto the built surface; rear: tray + inset lid (new M_SeatTray), chrome latch loop, life-vest placard,
  bulging pocket (M_SeatPocket) + band; new M_SeatSeam. Frames / arms / rails / X-leg / bag bar / studs = v2. Row-1 harness re-laid
  (strap follows the surface across its width).
- PSU v3 (CAB_PSU rebuilt from build_cabin4's v2 code; unchanged parts reproduce the old mesh exactly, max dev 0 mm): frosted lens panel
  in a raised surround (M_PSUFrost; RH divider), red call lamp (M_PSUCallLens), square keys (reading: sun symbol; CALL orange
  M_PSUCallKey), knurled vents in 16 mm housings at yr+0.050..0.140, grille 60 mm further aft (yr+0.172..0.282). Click spots unchanged.
  31 CAB_PSU_RdgLit meshes -> frosted panel (halves on RH); 21 CAB_PSU_CallLit -> red lamp, material M_OH_LitR (was LitB on the key).
- Window bezels v2 (CAB_WinBezels, 19 windows): rounded-square superellipse (n 5) 0.36 x 0.535 on the lining (bead 11 mm proud, base
  2 mm into the lining), quarter-ellipse funnel to an oval (n 2.2) 0.25 x 0.415 lip at skin - 0.083 (shade slot: shade skin - 0.060..0.063,
  grip to - 0.077), lip top 0.2 deg above the open grip (grip + shade edge show when open), tunnel from skin - 0.055 to the v1 skin cut-out
  ring + 40 mm flange. Lining-hole margin 24 mm all windows.

## Checks (r4)
- seat clash: only the row-1 harness vs its own seat (reel on the back top, as v2: 58 / 116 tris, v2 26 / 52). L07 back max y 11.534
  (exit 11.708). L11 to the aft partition 0.099.
- shades vs new bezels at 0, 25, 50, 75, 100 % travel: no contact (19 windows). Bezel vs fixed: only the lining (embedded base, 1502 vs
  v1 2340). PSU vs bins / liner same as v2.
- Tris: seats 222k -> 283k, PSU 72k -> 103k, bezels 11k -> 29k (interior LOD0 1.62M -> ~1.73M).

## Sheets (outputs only - photo crops, never committed / packaged / published)
pm_audit/29a_cpm2_seats.jpg, 29b_cpm2_psu_window.jpg, 29c_cpm2_aisle.jpg.

## On "deploy" (not done)
Swap main (DRY then real, backup), export, interior LODs (fix dump_scene skinned-node issue first: cabin_photo_survey.md side finding;
regenerate xml_vis_emis.json - CallLit / RdgLit names unchanged so the XML stays as is), XML check, deploy script, commit + push, ref.md
item 174, test card.
