# tools/gs7 - photo measurements for glareshield v7 / ears v7.2 (v0.57, 2026-10-11; cloud-side scripts, kept for reference)
- gs3/: overhang / lip / FGP measurements on the front and in-flight photos (overhang*.py, oh_*.py, lip3d.py, solve_*.py; results *.json).
  Heights are measured relative to the FGP top edge in each photo (absolute two-view depth is ill-conditioned along the line of sight).
- ear/: ear seam (lower edge of the grey lining under each glareshield end) - photo cameras (cams.py), epipolar matching (epi.py),
  seam points (seam.py -> seam.json, used for mainpanel_geom GLARE['v7']['ear_seam_pts']), comparison sheets (cmp*.py, tile.py).
Paths inside are the cloud workspace's (photosolve/...); see doc/ref.md item 91.
