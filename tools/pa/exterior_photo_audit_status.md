# Exterior photo-match audit r1 (2026-11-24) - sheet photo_audit_r1.jpg sent; NOTHING changed

the author (away) picked "Exterior photo-match audit".  Standing rule: "going for as accurate as possible" -> fix photo discrepancies.

## Method
- Device `tools\pa\pa_render.py` (r2 ca16ec27, background, read only; `_pa_render2.bat <cams.json> <out> <tag>`): per solved photo camera a
  Workbench shaded render, an object-id render (16 levels / channel, Standard view) and `_bx.npz` = ray-cast 3D point of every object-boundary pixel.
  GSE, BAKE_Panels, PrevCam hidden.  Out `_stage\pa\r1` (original cams), `r1b` (+bx), `r2` (refined cams).
- Cameras: front fff_rc (front front front.jpg), gar, tv2, ce, wt3 (k1 -0.0534), adac (= In air gear up.jpg, 1280x751), bada (Side Spoilers.jpg)
  and ls (Left Side.jpg) - the two side cams converted from list format (`tools\pa\cam_bada_d.json`, `cam_ls_d.json`).
- Cloud (photos private, cloud only): `pa_refine.py` refines each camera on the airframe silhouette (FUS_/WING_/EMP_/NAC_ vs background; rotation,
  lateral shift, dolly-zoom, zoom; Huber) -> `tools\pa\cams2\cam_*_r2.json` (residual median: fff 1.5, gar 1.5, tv2 2.5, ce 2.9, wt3 2.1, adac 1.3,
  bada 1.5, ls 1.0 px).  The front camera was near-orthographic (f 1e5 at 943 m) -> refined ~95 m out (f 10.8k): the tail now fits.
  `pa_match.py` signed offset of every boundary pixel to the orientation-matched photo edge along the normal; `pa_rank.py` / `pa_agg.py`
  (classes: silhouette, occluding contour by depth jump, coplanar outline); `pa_view.py` / `pa_obj.py` private review crops; `pa_sheet.py` sheet
  (our renders + measured offsets only).  Copies in `tools\pa\cloud`.

## Squawks (ranked)
1. HIGH - fin cap + rudder top too tall ~0.14 m: side D-BADA -0.142 m (29 pts, IQR 0), side OE-LJR -0.151 m, front -0.07..-0.11 m.
   HT height / span, bullet, fin LE and dorsal fin match.  Ours: fin top 7.801 m, HT top 7.215 (0.59 m above the HT); photos ~0.45 m.
   Overall height ours 7.278 m (MLG tyre bottom 0.523 -> fin top) vs published 7.24 m (same direction).
   Fix idea: lower the part above the HT ~0.12 m (fin cap, rudder top, beacon, top static wicks); keep HT, bullet, hinge line.
2. MEDIUM - aileron TE ~0.09 m aft of the photos: parked top view L -88 / R -101 mm (tabs -74 / -95), climb-out LH -106 (gar) / -212 (adac,
   probably deflected), under-wing RH -11 / tab -31 mm.  Check chord against the drawing first.
## Matching (within ~1.5-2 px, 20-40 mm)
- Fuselage side / front / underside outline, nose + radome (side), cockpit + cabin windows, main / service / baggage doors (side), wing planform,
  dihedral, span, nacelles + pylons, HT position + span, dorsal fin, belly fairing (side).
## Not judged
- ce engine close-up (camera too weak, chrome lip), image corners of tv2 / wt3 (wide angle), gear (photos retracting / struts compressed), flaps and
  ailerons in flight (deflected), radome width in tv2 (+0.08 m at the lens edge).
## Next (the author's OK needed)
- Pick: build the fin-top candidate (background Blender, new candidate .blend, review renders, then DRY -> "Deploy"); verify aileron chord.
