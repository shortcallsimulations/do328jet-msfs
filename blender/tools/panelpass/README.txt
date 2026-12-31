Final panel pass (v0.37, 2026-10-09) photo tools - run in Python 3 with numpy / scipy / opencv / pillow (paths are the cloud workspace's).
  camlib.py / solve_ped.py   camera solve of the author's wide blue-cockpit photo on the DU corners + CDU / RMU screen corners (cam_wide_ped.json)
  undistort.py               k1 undistortion of a solved photo
  ucam.py / rect.py          UHQ camera (camA4) + panel-plane / bezel-plane rectification
  bp.py                      'cockpit main panel.jpg' camera (camB, EXIF) back-projection onto the panel / glareshield planes
  tri.py                     two-photo triangulation (camB + UHQ) - poorly conditioned for points far off the centreline; see ref.md item 67
Blender side: blender/_camrend.py (render from a solved camera or a panel-normal ortho view), blender/_raypick.py (photo pixel -> model surface).
