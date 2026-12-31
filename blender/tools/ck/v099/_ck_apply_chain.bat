@echo off
echo start > "C:\dev\do328jet\blender\tools\ck\v099\_ck_started.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\ltx\_ltx_apply.py" -- apply_bg "C:\dev\do328jet_model\DO328JET_Exterior_ck1_tmp.blend" "C:\dev\do328jet\blender\tools\ck\ltx\DO328_LTX_CK_plan.json" > "C:\dev\do328jet\blender\tools\ck\v099\_1_apply.log" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_ck1_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v095\ltx_lift_bg.py" -- "C:\dev\do328jet_model\DO328JET_Exterior_ltxck_new.blend" 0.5 > "C:\dev\do328jet\blender\tools\ck\v099\_2_lift.log" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_ltxck_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v095\ltx_gapdiag_bg.py" -- "C:\dev\do328jet\blender\tools\ck\v099\gapdiag.json" > "C:\dev\do328jet\blender\tools\ck\v099\_3_gap.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v099\_ck_done.txt"
