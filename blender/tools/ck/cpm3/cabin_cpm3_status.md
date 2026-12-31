# Cabin fix batch cpm3 (2026-10-24) - galley + bins - BUILT IN A COPY, REVIEW SHEETS SENT; awaiting the author's OK + "deploy"

the author after the v1.14 deploy: "Go ahead for 2 and 3 after this deploy" (round-1 items 6 galley, 9 bins). Main untouched (029dc543, v1.14).

## Build (device tools/ck/cpm3)
- `_cpm3_build.py` (b549 md5 71fefdab): `blender -b <main> --python _cpm3_build.py -- <out.blend> <result.json> [galley,bins]`, background
  on the main, saves a COPY (D:\do328_work\blend\DO328JET_Exterior_cpm3_tmp.blend). Runs _cpm3_r1.bat / _cpm3_r2.bat; views
  cab_cpm3_views.json (p20_galley, p43_bins_open from cpm1 + g_face, g_coffee, g_floor, b_placard); JPEGs blender\review\_jpg\cpm3\r2.
- Cloud sheets: /home/claude/do328/cpm3/sheets (sheets_cpm3.py, cap_r2.json) -> outputs pm_audit/30a_cpm3_galley.jpg, 30b_cpm3_bins.jpg.

## Changes
- CAB_Galley body: beverage recess cut 6 cm deeper (0.26) and 1 cm lower (1.497-1.700 above the carpet) - one EXACT boolean (slot 1).
- CAB_GalleyFittings rebuilt (face outline and kept v1 parts checked against the old meshes: 0 mm): two coffee makers (black body, five
  lamp buttons, instruction placard, brew drawer with red handle, open pot bay with a chrome pot + black lid / handle on a warmer plate),
  back panel; switch / lamp strip with a speaker above them; drawer row (white fronts, recessed pulls, placards, red centre latch) in the
  top of each compartment over smaller containers (0.27); sill instead of the shelf; handset kept, coiled cord (helix) hanging over the
  drawers back into the panel; red rail latches, phone panel, outboard column as v1. New mats M_GalleyLamp{Green,Amber,Red}.
- Trolleys: M_TrolleyNavy slots -> new M_TrolleyPanel (brushed aluminium 0.46 / metallic 0.6).
- NEW CAB_GalleyFloorPlate (INT_Galley): black anti-slip plate (M_AntiSlip) from the galley face to the lav front, wall edge ray-cast
  (door opening -> -0.95), aluminium edge strip on the aisle side. Touches the liner foot only.
- NEW CAB_BinPlacards (INT_Overhead): MAX LOAD 22.5 kg / 49.6 lbs placard (silver frame, white face, dark text) on the aft wall of
  each RH bin at BL -0.30, WL 3.38 (ray-cast hits 6.691 ... 13.292). 15.6k tris.
- Not done: the vent louvre of photo 43 (inner face of the one-piece real door; our bi-fold door hides that face when open).

## Checks (r2)
galley face vs body 0 mm, kept fittings 0 mm, fittings 9,268 tris (v1 3,748), clash only plate vs liner foot (44 tris), placards no clash.

## On "deploy"
Swap main (finish script like _v114_finish.py, swap via _v113_swap.py), export, interior LODs (run115 like run114), XML unchanged
(CAB_GalleyFloorPlate / CAB_BinPlacards are plain geometry), deploy script, commit + push, ref.md item 175, test card.
