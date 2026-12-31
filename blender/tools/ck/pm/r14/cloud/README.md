# r14 cloud tools (audit item 4: windshield head tilt, v1.02) - copies of the working scripts in the cloud workspace /home/claude/do328/r14
- Camera / photo helpers: cam2.py (UHQ with k1/k2 refit), solve_dcp*.py (the author's centre photo: points, glass bottom edge, post edges;
  solve_dcp3 = k1 fixed from plumb_fit.py), plumb_dcp.py / plumb_fit.py (plumb-line lens fit), jn_cams_p.json (cr/jn cameras in geo.Cam form).
- Measurements: photo_target.json / photo_edges.json (UHQ glass edges), dcp_glasstop.json, photo_bot.json, photo_post.json (the author's photo),
  blue_meas.py / p14_meas.py (model minus photo along the glass, mm), compare14.py (before -> after in all cameras).
- Overlays / sheets: idovl.py, ovl.py, crop.py, zc.py, cmp_uhq.py, sheet14.py (writes outputs pm_audit/5_r14_review.jpg; photo crops, outputs only).
- Builder: ../r14_build.py (field) + ../r14_fold.py (fold check) -> ../r14_data.json -> ../_r14_apply.py.
- Reference photos are not in the repo (the author's centre photo was sent in chat; cloud copy r14/ph/dcp_centre.jpg).
