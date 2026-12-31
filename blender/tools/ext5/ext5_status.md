# Exterior texture prep (ext5): quad step 5 + small exterior items - 2026-10-21 (built overnight, APPLIED 2026-10-21, main ab58d57e)
the author (10-20 late): "Apply and deploy [C2] ... keep working through the queue ... With the external stuff focus on the small open
items and the quad rebuild. There's plenty of reference photos and I included some new ones of the doors and rain gutters." +
"Remember we're going for as detailed as possible. Would like to have the exterior ready to be prepared for texturing and painting tomorrow."
Rules kept: review copies + comparison sheets only; main .blend NOT saved, nothing exported / deployed / committed.

## Tools (device C:\dev\do328jet\blender\tools\ext5, cloud /home/claude/do328/ext5)
- _ext5_dump.py (hygiene stats + step-5/6 geometry), _ext5_probe.py (objects / skin crops / props / anim keys), _ext5_poke.py
  (interior parts outside the skin), _ext5_texinv.py (areas per object / material for the texture plan), _ext5_armchk.py.
- _ext5_rev.py: generic background review runner (phases -> module funcs; views with look-at cameras, 'only', 'wire' overlays,
  per-view frame; dumps; review .blend copy). Never saves the main file.
- _ext5_clean.py (R2): texture-prep FREEZE + CLEAN, _ext5_items.py (R5: doors, exit handles, RH emergency lights), _ext5_items2.py (canoes, wipers, toe board),
  _ext5_topo.py (R2: topology pass), _ext5_batch.py (run_all = items + items2 + clean + topo + checks), _ext5_apply.py (live timer,
  backup DO328JET_Exterior_pre_ext5.blend, run_all, must equal review ext5_final_r5 'final' phase, then save; writes _ext5_apply_result.json).
- _ext5_topo3.py (applied follow-up: handle islands re-split, WING_Main slivers), _wiper78.py (wiper sweep review: margins, re-drape,
  renders + wiper-only masks from solved photo cameras; review copy only).
- _ext5_texaudit.py: read-only texture-readiness audit (scales, modifiers, shared meshes, UV layers, winding, open / non-manifold edges,
  duplicate faces, signed volume). Runner fix (R4 runs): objects a phase creates were left hidden after the first 'only' view (renders +
  the saved review copy); the runner now keeps their own visibility and restores the original visibility before saving the copy;
  new per-view 'cull' option (backface culling = what the sim draws).

## Survey (main 2f420dac)
- 403 visible exterior meshes (BAKE_ / CUT excluded), 1.67 M tris; 10,900 n-gons in 288 objects; 12 live booleans (WING_Main x3, EMP_Fin
  x2, EMP_HT, elevators, elevator tabs, pylons, roof hatch, RH boot, dorsal fin); 3,888 loose verts; 1,028 zero-area faces; 6 objects
  with UVs (GLASS_Cockpit + gauge dials).
- 808 of WING_Main's 812 n-gons are planar (< 0.2 mm); only the refuel-pocket floor (184-gon) is not (3 mm). The cutter materials the
  TRANSFER booleans appended (M_Cutter / None) are unused slots (no face uses them; not in the exported glTF).
- Lower anti-collision light exists (LIGHT_ACLBottom, STA 11.11-11.29) - item closed. No fuselage drain masts modelled (no photo).

## Texture-prep FREEZE + CLEAN (quad step 5) - review ext5_clean_r2, final numbers from ext5_final_r5 (1117 s, ok)
- Shape-preserving: booleans applied (pre-boolean mesh kept as <mesh>_pre_ext5 + modifier settings in 'ext5_bools' -> restore()),
  degenerate edges / zero-area faces dissolved (1 um), loose verts deleted, every n-gon -> BEAUTY triangulation + join_triangles inside
  that n-gon (same material / sharp / seam / UV), zero-area tris from collinear n-gon points fixed by edge rotation, unused trailing
  cutter material slots dropped.
- Result (411 targets, 307 meshes changed, 12 booleans applied): n-gons 10,928 -> 0; loose 3,888 -> 0; zero-area 1,028 -> 472 (pre-existing
  degenerate gear / bay faces + 21 new in BAY_LPAir_Recess / GLASS_Cockpit - invisible); max vertex move 0.018 mm; tris of the 307 changed
  meshes 1,672,730 -> 1,669,601 (whole exterior ~2.22 M tris, 1.18 M faces); shaded renders identical (< 1 grey level). Caps / walls -> quad ladders (rudder top, fin root trim, flap / aileron ends, cove walls, radome aft face).
- Long thin boolean facets -> thin tris (same shape). Refuel-pocket slivers sit on the wing skin UNDER the de-ice boot (hidden).
- Sheet outputs/review/ext5_quad5_clean_review.jpg.

## Small items - review ext5_items_r2 -> ext5_final_r5 (all checks 0)
- v0.84 #13 "rain sill over the RH service door too large": it was CAB_SignExitService (cabin EXIT sign) standing 67 mm OUTSIDE the skin
  above the door (141 / 144 verts outside). Moved onto CAB_Liner just above the service-door opening, tilted to the liner normal.
  Real drip rails added: DET_RainGutter_SvcR (STA 13.66-14.41, WL 3.28) and DET_RainGutter_BagL (15.20-16.45, WL 3.54; seen on OE-LJR,
  not on D-BADC). Section 11 mm base + 4.5 mm drip lip, tapered ends, M_Blockout.
- #15 cargo-door "straw parts": arm / door bracket / jamb fitting 13-15 mm out of the skin -> all three 19 mm inboard (arm location keys
  shifted, pivot + bracket move together, swing unchanged). 40 mm (r1) clashed with the skin / jamb at frames 75-100; a sweep
  (_ext5_armsweep.py) picked -19 mm: 0 parts outside when shut, >= 4 mm margin, least open-state contact (arm vs door bracket at
  frames 90 / 100: 16 / 44 verts, was 126 at 100 - inside the hold, hidden). Service-door set 4 mm inboard (fitting was 1 mm out). Outside: 0 / 0.
- #14 / #15 handles: the main door's recess + lever transferred onto DOOR_Service_R (STA 14.17, WL 2.29, photos N100UJ / OY-NCW) and
  DOOR_Baggage_L (STA 15.82, WL 2.29, photo D-BADC) - height above each door's own skin per vertex (+0.6 mm), children of the doors.
  Exit handles: HATCH_TypeIII_R_ExtHandle (photo "1R door", 0.20 x 0.075 at STA 5.51 WL 2.41), HATCH_TypeIII_L_ExtHandle (D-BADC,
  0.10 x 0.045 at STA 11.884 WL 2.40). Arrows / placards = decals.
- #16 flap canoes: aft canoe parts stood 16-17 mm above the flap's upper surface near the flap TE -> verts kept 2 mm under the flap skin
  (8-10 verts per canoe, max 19.4 mm). Above: 48 verts (max 17.4 mm) -> 0.
- #10 wipers: hub 62 mm UNDER the NS4b nose skin, lower arm through it -> hub + lower arm lifted along the shaft over the full sweep
  envelope (hub +79 mm, lift ends at r 0.138 m; blade, sweep and rain mask unchanged). Vertex x sweep-angle samples under the skin:
  L 2415 / R 2413 (max 77 mm) -> 0 / 0.
  Park pose kept (328JET photos: blade along the sill outboard of the hub, arm hanging down). "more nose shape" shows a wiper stopped near
  the top of its stroke -> real sweep larger than our ESTIMATED 72 deg (not changed).
- Toe board (found by the interior-poke scan, _ext5_poke.py): CKPT_FootwellFwd (v0.90d) stood up to ~12 cm beyond the skin's inner
  surface on both sides = dark triangles on the nose below the side windows -> 4 verts clamped 4 mm inside the skin (max move 128 mm, plate
  stays flat). Beyond the inner skin: 4 -> 0. (Interior object -> the apply changes the Interior export too.)
- Other poke-scan flags (CentrePost, DocDoor_Frame, EFB mounts, CAB_Floor, EnvOccluder): renders show nothing visible (gaps / inside the belly
  fairing) - no change.
- Nose shape check (sheet ext5_nose_check.jpg, PIL silhouettes vs solved cameras): side profile (ACJet, 2.85 px rms) matches; head-on (3102)
  within ~1-1.5 cm; 3/4 within ~2-3 cm -> no change proposed. NLG wheel height differs between aircraft (3102 ~14 cm lower, ACJet ~9 cm higher
  than the model) -> strut extension / load, not changed.
- R4/R5 (after checking the r2 renders against the photos): the main door's handle object carries a 15 mm dark lock disc 0.24 m above
  the lever - the copies put it on the service and cargo doors too (black dot in the cargo-arm render); their photos show nothing
  above the handle -> the transfer keeps only the islands whose centre is within 0.12 m of the recess height (R4 filtered by radius
  and also dropped the recess end caps - fixed in R5: recess 216 verts + lever 514, disc 102 dropped).
- R5: the round light-ring / dark-centre fittings in the RH photos ahead of the RH service door and ahead of the RH forward exit are
  the external EMERGENCY LIGHTS 4LD / 2LD (TMJ Lights Fig. 48; LIGHT_Emergency, built from extdet_geom.EMERG_LIGHTS with the RH pair
  at 'Fig. 48 order + LH height - INFERRED'). Photos: 4LD 0.135 m ahead of the door edge, STA 13.67 / WL 2.31 (OY-NCW, N100UJ; model
  13.53 / 2.32); 2LD STA ~4.88 / WL ~2.48, level with the exit window's bottom ("1R door" 4.89/2.51, OY-NCW 4.82/2.44, N100UJ
  4.92/2.48; model 4.95 / 2.32). Both moved over the skin (height above the skin kept per vertex; bezel 55 mm / lens 35 mm unchanged).
  (R4 had added a separate 'port' there - dropped, it was 4LD.) On apply also update extdet_geom.EMERG_LIGHTS: '2LD': ('R', 4.880,
  2.480), '4LD': ('R', 13.670, 2.310) and the ref.md emergency-light row, so a rebuild keeps them.
  Not changed: LH 1LD (6.15 / 2.21) sits 6 cm from the S3 static port (6.10 / 2.26) - both from D-BADA; OE-LJR shows one fitting there.

## Topology pass (_ext5_topo.py, after the freeze) - normals that bake correctly
- Audit of the frozen exterior (_ext5_texaudit.py): no object scale / negative scale / modifier / shared mesh left; UVs only on
  GLASS_Cockpit + 5 bay gauge dials. Flags: ANT_VORLOC_L closed but INSIDE OUT (every face inward - the sim culls its outside;
  pre-existing), BAY_LPAir_Recess and LIGHT_LandingWell_L/R strips wound against the rest (pre-existing), WING_Main spoiler-lip ends
  (4 back-to-back face pairs + 3 folded slivers = zero-thickness fins left by the applied SplLip booleans; were already in every export
  since the exporter applies the booleans), MLG_Bay_L 1 back-to-back zero-area pair (from the clean pass).
- Pass: back-to-back duplicate faces + folded faces < 0.5 mm2 deleted (accepted only if the winding errors drop and no open edge is
  added), remaining wrongly wound faces turned to match their mesh's largest consistent region, closed parts with a clearly negative
  volume (> 2 % of their box, double precision about the centroid) turned right way out. No vertex moves.
- Test on the r2 copy: 6 meshes; wrongly wound edges 70 -> 0, duplicate faces 5 -> 0, inside out: ANT_VORLOC_L only; exterior flags
  6 meshes -> 0. (A first single-precision volume test also flagged 10 tiny closed parts far from the origin - false, fixed.)
- Reviews r4 / r5 (ext5_final_r4 1099 s, ext5_final_r5 1117 s, both ok): same result on the real build - 6 meshes, 70 -> 0, 5 -> 0, ANT_VORLOC_L; exterior flags
  4 meshes in the main file (VORLOC_L, LPAir recess, both landing wells) -> 0 after. Visible change: the LH VOR/LOC antenna body
  reappears with culling (it showed only its base plate from outside); the well / recess strips and the lip fins (3-8 mm2) are not
  visible at render scale - they matter for baking.
- Sheet outputs/review/ext5_topo_review.jpg (renders with backface culling, like the sim).

## Texture sets - draft assignment (texsets_draft.json; areas = all faces incl. inner skin faces, from texinv)
| Set | Objects | Area (all faces) | px/m at 2K / 4K / 8K (70 % packing) |
|---|---|---|---|
| FUSELAGE (FUS_ skin + fairings + radome, DOOR_, HATCH_, DET_) | 57 | 370 m2 (outer painted ~170) | 89 / 178 / 356 (outer only: 4K 263, 8K 526) |
| WINGS (WING_ incl. controls, boots, canoes) | 71 | 120 m2 | 157 / 313 / 626 |
| GEAR + BAYS (MLG_, NLG_, BAY_) | 123 | 81 m2 | 190 / 381 / 762 |
| TAIL (EMP_) | 38 | 69 m2 | 206 / 412 / 823 |
| NACELLES (NAC_, PYL_) | 44 | 57 m2 | 226 / 453 / 906 |
| ENGINE (ENG_) | 18 | 55 m2 | 230 / 461 / 922 |
| DETAILS (ANT_, PROBE_, LIGHT_, wipers, wicks, ports) | 48 | 3 m2 | 972 / 1944 / 3888 |
| GLASS (material only) | 4 | 8 m2 | - |
- Fuselage: DECIDED one 8K set (the author 2026-10-21; ~2 mm/px on the outer skin; the alternative was two 4K sets FWD / AFT). Hidden faces (inner skin, cove interiors, under boots) get minimal UV space.

## Still open (exterior)
- #8 dorsal shadow kink, #9 dark windows (material test in the sim), #11 "two curved yellowish lenses" at the tail cone (no yellow
  material aft of STA 17; need the author's screenshot / camera), pinned nose corner (cockpit registration question), VGs / drain masts
  (no photo), custom normals on the whole quad fuselage (option), MSFS exterior LODs (after UVs), pitot ring placeholders (paint at
  the unwrap), NLG hose fix (batch G, cloud only).

## Texture prep - proposal for the next session (numbers from _ext5_texinv.py on 2f420dac)
- Painted areas (one side of the 20 mm skins ~ half the listed area): fuselage skin + dorsal / belly fairings + radome ~170 m2 outer;
  wing + controls + boots ~105 m2 (both wings, upper + lower); empennage (fin, dorsal fin, HT, rudder, elevators) ~58 m2; nacelles ~2 x 12 m2;
  gear + bays ~80 m2 (mostly hidden / small parts). 158 materials on the exterior (M_Blockout 458 m2, M_Control 52, M_NacPaint 30 ...).
- Proposed texture sets (each = albedo BC7 + normal BC5 + COMP; VRAM incl. mips: 4K map ~21 MB, 2K ~5 MB, 8K ~85 MB):
  FUSELAGE (skin, fairings, radome, doors / hatches outer faces, tail cone, gutters, handles; livery) 4K or 8K albedo;
  WINGS (both, own L/R islands; livery) 4K; TAIL (livery) 4K; NACELLES + PYLONS (livery) 4K; ENGINE internals (common, shared UVs L/R) 2K;
  GEAR + BAYS (common) 4K; DETAILS (antennas, probes, lights, wipers, wicks; common) 2K; decals (registration / placards).
  All-4K: ~420 MB exterior; with an 8K fuselage albedo ~480 MB. The 10-12 plan said ~81 MB for the exterior (~275 MB aircraft).
  DECIDED: 8K fuselage + 4K wings / tail / nacelles / gear + 2K engine internals / details (~480 MB exterior).
- UV rules: one mesh both sides with own L/R islands (liveries differ L/R); fuselage cut along the belly centreline (stripes stay continuous
  over the crown); wing upper / lower per side (LE boot separate island); fin L/R split at LE / TE; matched texel density per set; hidden
  faces (under boots, cove interiors) shrunk; FREEZE after sign-off (the ext5 freeze makes this possible - no live booleans left).
- Painter: UVTile / single tile 1001 projects so the MCP can bake (DU lesson: Default projects report no enabled UV tiles); bake the
  BAKE_* panel-line sources (switch the pass-1 plates to smooth=True + bake_normals first).

## Sheets (outputs/review, photo crops local only)
- ext5_quad5_clean_review.jpg (clean pass), ext5_items_doors_review.jpg (sign / gutters / handles / arms / exit handles / emergency
  lights 2LD 4LD), ext5_items_wing_nose_review.jpg (canoes / wipers / toe board), ext5_topo_review.jpg (topology pass, culled renders),
  ext5_nose_check.jpg (nose silhouettes). Final review: blender\review\ext5_final_r5 (report.json ok, review copy DO328JET_review_ext5final.blend).

## APPLIED 2026-10-21 (the author: "Ok to apply, keep the drip rail. 8k is good for textures and yes you can widen if that's more accurate")
- _ext5_apply.py ran in the live session: backup backups\DO328JET_Exterior_pre_ext5.blend (2f420dac), run_all = review ext5_final_r5. Its own
  match check said False - a false negative: json sort_keys ordered the int frame keys of the overlap checks numerically while the review
  report has them as strings; the normalised diff of the two result keys was 0 -> saved by hand: main e1d605cd (65.9 MB). Script fixed
  (round-trip before comparing, _ext5_apply 40bc232b).
- Follow-up topology pass _ext5_topo3.py (backup backups\DO328JET_Exterior_pre_ext5b.blend = e1d605cd -> main ab58d57e): the copied
  service / cargo handles had their three islands merged at touching end walls (8 four-face edges each) -> edges split again (like the
  source DOOR_MainHandle_L); WING_Main: 3 folded slivers (0.09-0.23 mm2) at a spoiler-lip end deleted. No vertex moved.
- Final audit of the saved main (_ext5_texaudit, ab58d57e): 411 exterior meshes, ~2.22 M tris; wrongly wound / duplicate / non-manifold /
  inside-out: 0; no modifiers, non-uniform or negative scales, shared meshes. Identical per object to the r5 review copy (before topo3).
- Builder source updated so a rebuild keeps the emergency lights: extdet_geom.EMERG_LIGHTS 2LD ('R', 4.880, 2.480), 4LD ('R', 13.670,
  2.310) + doc\ref.md row (local edits, NOT committed; originals in backups\*.bak_ext5).
- Drip rails: both kept (the author). Fuselage texture: 8K (the author) -> texture plan below uses one 8K FUSELAGE set.
- Wipers: checked, NOT widened - see below. Nothing exported or deployed: Exterior + Interior export / deploy waits for "deploy".

## Wiper sweep check (review ext5_wiper78, sheet outputs/review/ext5_wiper_sweep_check.jpg)
- Photos with the wipers stopped up ('more nose shape' 3102 head-on, 'nose shape' 3/4) through their solved cameras: the model's wiper
  outline at 72 deg lands on the photo blades in both (end-point fit 72-74 deg per wiper); 77 / 84 deg move the blade further inboard,
  away from the photos. 'front.jpg' (wet runway, wipers running, camera solved on the windshield corners, inlets, MLG hubs) shows both
  mid-stroke (~25-55 deg) - confirms the hub positions and the sweep direction. -> 72 deg is the photo-matched value; kept.
- Model limit: past ~78 deg the blade tip runs off the glass into the retainer (78: 1 vertex 1.4 mm, 80: 12 vertices).
- Shape difference seen (not changed): the real arm rises from the hub to an elbow and the blade reaches the top inboard corner
  (model blade top ~10 cm lower) - a possible wiper-shape refinement from these photos.

## Apply procedure (done 2026-10-21, kept for reference)
- Live Blender, main file clean (not dirty) and not applied yet: run tools\ext5\_ext5_apply.py (timer). It checks review\ext5_final_r5\report.json
  ok, writes backups\DO328JET_Exterior_pre_ext5.blend (md5 checked), runs _ext5_batch.run_all, compares the result key with the review's
  'final' phase and saves only on a match. Undo: restore the backup, or per object _ext5_clean.restore(ob) (pre-boolean mesh kept).
- Then update extdet_geom.EMERG_LIGHTS (2LD / 4LD) + ref.md, export Exterior + Interior (sign + toe board are interior objects) and deploy
  only on "deploy". Tool md5s (device): _ext5_items 7686f048, _ext5_items2 ebd7dde3, _ext5_clean 9771e797, _ext5_topo ad9ad7d0,
  _ext5_batch 596577be, _ext5_apply a6e68b00, _ext5_rev bbc40132.

## Decisions (the author 2026-10-21)
1. Apply: yes (done).  2. Cargo-door drip rail: keep.  3. Texture tier: 8K fuselage (~480 MB exterior with 4K for the other sets).
4. Wipers: widen only if more accurate -> photo check says 72 deg is right, kept.  Still open: #9 dark-window glass test in the sim,
#11 tail-cone "yellow lenses" (screenshot / camera needed).
