# blender/tools/skin - fuselage skin layout survey (cloud tools, 2026-10-21)

Purpose: map the real 328 skin joints, laps, frame / stringer rivet rows and small skin features (LH side) for the 8K FUSELAGE
rivet / panel-line height map. Sources: TMJ-Structures + Nose.png frame stations (drawing) and the author's stripped test-article photos
(p13 = LH close side, p3 = LH full length; reference only - never committed or packaged; the scripts read them from the cloud
workspace /home/claude/do328/ns/ph).

- fsurf.py      model outer-skin surface from blender/tools/ck/sv/_fus_sections.json (STA 1.55-21.55 step 0.05, 180 polar bins,
                empty bins filled periodically); FR stations (drawing / equal-pitch estimate); r_skin(), at(), hit() back-projection.
- lm.py         landmarks (geo.py from blender/tools/ns + cabin windows, door / Type III / baggage edges on the skin).
- s13.py, s3.py camera solves for p13 / p3 -> cam_p13.json (window rms 1-2 px), cam_p3.json (rms 4.5 px, windows 0-2.5 px).
- unwrap.py     rectified skin map of the LH side seen in a photo (x = STA, y = polar angle); uwcrop.py crops with STA / angle ticks.
- trace.py      ridge tracing of joints / laps in an unwrap; rows.py rivet-row profiles (DoG dark-dot response).
- overlay.py    frame-station / constant-angle grid projected on a photo; crop.py, pair.py crop helpers.
- skin_layout_v1.py -> skin_layout_v1.json (frames, joints, laps, stringer rows, surrounds, features, open items; every item tagged
                drawing / photo / estimated).  review_v1.py -> outputs/review/skin_layout_v1_review.jpg (contains photo crops - LOCAL ONLY).
Frame of the layout: STA mm, polar angle th deg about zc(STA) of the model skin (0 crown, 90 LH side, 180 keel); RH = mirror unless noted.
