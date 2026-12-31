DO328JET centre pedestal profile fit (cockpit detail pass 4, 2026-10-07)
Run in the cloud workspace (numpy / scipy / PIL), not in Blender.  Paths inside point to the session copies:
  /mnt/user-data/outputs/mp3/camB_half.json, camA4_half.json  = ..\camB_half.json, ..\camA4_half.json
  /tmp/claude-0/uhq/B_undist_half.jpg, A_undist_half.jpg        = undistorted half-size photos (photo B 'cockpit main panel', photo A UHQ)
Chain: fitprof.py (camera B, single arc) -> fit2.py (corrected handout rows) -> fit3.py (front plane + arc + plane + aft plane)
       -> fitA.py (camera A) -> fitJ.py (joint, quadrant marks with free rows) -> rim.py (rim edge tracking, rim.json)
       -> fitK.py (joint + rim widths: the adopted fit, fitK.json) ; fitJ2.py = sensitivity runs ; lev.py = knob height / angle check.
Adopted: front 35.75 deg, R 0.1052, th0 -40.73, a_q 39.35, aft 14.65, rim outside the outline 1.3 mm; rms 3.5 px.
