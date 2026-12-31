def visor_components():
    """v1.06 (r18, tools/ck/pm/r18; the author: 'Yes you can make the visors click and dragable'): sun visors L / R.  One clip visor_<l|r>
    (msfs_export 2a, sampled from the keyed actions of CKPT_Visor_<s>_Mount + CKPT_Visor_<s>): 0 = stowed (flipped up above the
    windshield = the clip rest), 40 = down at the windshield, 100 = down at the side window.  L:DO328_VISOR_<s> 0..100 (0 at a new flight =
    stowed).  Grab box CKPT_Visor_<s>_Click: ASOBO_GT_Lever_DraggingWheelLeftDrag_Axis in trajectory drag mode synced to the clip (drag the
    visor along its path), wheel +-5, a click without a drag steps stowed -> windshield -> side -> stowed."""
    x = ['\t\t<!-- ===== sun visors (r18: clip visor_<s>, L:DO328_VISOR_<s> 0 stowed / 40 windshield / 100 side window; drag, wheel, click) ===== -->']
    for s in ('L', 'R'):
        v = 'L:DO328_VISOR_%s' % s; nd = 'CKPT_Visor_%s_Click' % s; clip = 'visor_%s' % s.lower()
        x += ['\t\t<Component ID="%s" Node="%s">' % (nd, nd), '\t\t\t<UseTemplate Name="ASOBO_GT_Lever_DraggingWheelLeftDrag_Axis">',
              '\t\t\t\t<NODE_ID>%s</NODE_ID>' % nd, '\t\t\t\t<ANIM_NAME>%s</ANIM_NAME>' % clip, '\t\t\t\t<ANIM_CODE>(%s, number)</ANIM_CODE>' % v,
              '\t\t\t\t<ANIM_LENGTH>100</ANIM_LENGTH>', '\t\t\t\t<ANIM_LAG>120</ANIM_LAG>',
              '\t\t\t\t<USE_TRAJECTORY_DRAG_MODE>True</USE_TRAJECTORY_DRAG_MODE>', '\t\t\t\t<DRAG_ANIM_NAME>%s</DRAG_ANIM_NAME>' % clip,
              '\t\t\t\t<DONT_CREATE_SOUND_ANIM_TRIGGERS>True</DONT_CREATE_SOUND_ANIM_TRIGGERS>', '\t\t\t\t<NO_ARROWS/>', '\t\t\t\t<CURSOR>Grab</CURSOR>',
              '\t\t\t\t<DRAG_CODE>100 (M:DragPercent) * 0 max 100 min (&gt;%s, number)</DRAG_CODE>' % v,
              '\t\t\t\t<POSITIVE_AXIS_CODE>(%s, number) 5 + 100 min (&gt;%s, number)</POSITIVE_AXIS_CODE>' % (v, v),
              '\t\t\t\t<NEGATIVE_AXIS_CODE>(%s, number) 5 - 0 max (&gt;%s, number)</NEGATIVE_AXIS_CODE>' % (v, v),
              '\t\t\t\t<DOWN_CODE>(%s, number) (&gt;O:_VisorStart)</DOWN_CODE>' % v,
              '\t\t\t\t<RELEASE_CODE>(%s, number) (O:_VisorStart) - abs 1 &lt; if{ (%s, number) 20 &lt; if{ 40 } els{ (%s, number) 70 &lt; if{ 100 } els{ 0 } } (&gt;%s, number) }</RELEASE_CODE>' % (v, v, v, v),
              '\t\t\t</UseTemplate>', '\t\t</Component>']
    print('visor behaviours', 2)
    return x
