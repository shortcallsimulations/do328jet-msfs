DO328JET - INTERIOR HAND-OFF PACKAGE v2 (cockpit + cabin)        Short Call Simulations, 2026-11-12, based on build v1.53
=====================================================================================================================
Files (keep them all in one folder; the links are relative)
  DO328JET_Cockpit_Handoff.blend    the COCKPIT you work in (flight deck, glareshield, main panel, pedestal, overhead panel).
                                    The cabin is linked in read-only as "REF_CABIN_LINKED (read-only)" so you can see the join.
  DO328JET_Cabin_Handoff.blend      the CABIN you work in (cabin, seats, bins, galley, lav, baggage, the cockpit door and its
                                    knob). The cockpit is linked in read-only as "REF_COCKPIT_LINKED (read-only)".
  DO328JET_InteriorRef.blend        the whole interior as delivered, used only as the link source for the two files above.
                                    Do not edit it. The linked half shows the package as delivered, not your edits in the other file.
  DO328JET_ExteriorRef.blend        the exterior, linked into both files as "REF_EXTERIOR_LINKED (read-only)". Do not edit it - it is
                                    the fixed shell your interior has to fit.
  handoff_keep_list_v2.csv / .json  every interior object: KEEP or FREE, why, pivot (BL / STA / WL, metres), remodel flag.
  handoff_keep_list_cockpit.* / handoff_keep_list_cabin.*   the same list split by file.
Images are packed in each .blend.

The rules that matter
  1. Every object tagged handoff = KEEP (red in Solid / Object colour view) is driven by the sim (moving part, switch, knob, door,
     click spot, light-up part). Its NAME, PIVOT (origin + rotation), PARENT and ANIMATION must not change. You may reshape or
     re-texture its mesh as long as it still moves correctly about the same pivot and stays inside the same click area.
  2. Every object tagged handoff = FREE (green) is static shell / furnishing: rebuild, merge, split or rename freely.
  3. KEEP - REMODEL ALLOWED (orange, custom prop handoff_reshape = 1): the tiller, both power levers (G/A buttons, cut-off
     latches), the flap lever, the parking-brake handle and the four crew-seat armrests (CKPT_SeatArm_*). The yokes, control
     columns and rudder pedals stay as they are (red). The crew seats themselves, their sheepskin covers and seat tracks are FREE
     and can be rebuilt freely.
     Rebuild these meshes as you like (new shape, new topology, new materials), but keep each object, its name, origin, rotation,
     parent and custom properties - they carry the animation. Edit the mesh or swap the mesh data; never apply transforms or move
     the origin. The part must clear its slot / gate through its full travel (see the spec). Their click spots (yellow,
     handoff_reshape = 2) may be resized or moved onto the new handle; keep their names and parents. Where a remodel-allowed part
     has no separate click spot (tiller knob, G/A buttons, flap lever, parking brake, armrests), the mesh itself is the
     mouse area.

Focus areas: where the side walls meet the instrument panel, and the window frames and pillars (see the spec).

Not in the package: the EFB tablets and their mounts. They stay in our master file; leave the mount points on both side consoles
(at the window sills) clear.

Frame: Blender axes as in the files - X = BL (+ left), Y = STA (aft), Z = WL; metres; do not move the origin or apply a global
transform. Return both .blend files (preferred) or glTF / FBX with the same object names. The full spec (budgets, materials,
windows / doors, moving parts, what we check on return) is in the separate hand-off spec document.
