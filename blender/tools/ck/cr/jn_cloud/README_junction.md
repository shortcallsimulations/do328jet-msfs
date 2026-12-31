# Cockpit junction review tools (2026-10-18)

Cloud copies of the scripts behind the glareshield / A-post junction review (claude/cockpit_rebuild_status.md).

- jn/cams.py - the six panel-registered photo cameras (blue, capt, uhq, lg, gsf, p14; lifted frame), proj / ray / tri helpers.
  Photo files are NOT included (reference only, local).
- jn/closeout.py - builds the closeout panel (rail-bottom / face-bottom upper edge, wedge to the hockey-stick tip, shelf on the lining,
  protruding lip, side filler) -> closeout_L.json; jn_closeout.py / jn_build.py on the device turn it into CKPT_GSCloseout_L/_R.
- jn/sheet*.py, pairs.py, edgeov.py, crops.py, fcrop.py - comparison sheets / edge overlays / gridded crops.
- jn/tipfind.py, pwedge.py, glassov.py, band.py - face tip detection, panel-wing edge back-projection, glass-plane height lines.
- p14/ - camera solve for the straight-on panel photo (edges*.py, solve14.py, landmarks_px.json, cam_p14*.json).
- ns/ns4c.py - NS4c corner refinement (shorter land-edge taper around STA 3.16); ns4c_eval.py checks; _ns4c_postfield*.json = the
  analytic post-displacement parameters used by tools/ck/cr/ns_post.py (SY 0.15 = proposal).
