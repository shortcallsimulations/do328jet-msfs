@echo off
echo start > "C:\dev\do328jet\blender\tools\ck\ltp\_v095a_started.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\ltp\cb_build9.py" -- "C:\dev\do328jet\blender\review\cb_r9\DO328JET_review_cb9.blend" > "C:\dev\do328jet\blender\review\cb_r9\_build.log" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\ltp\ltp_build2.py" -- "C:\dev\do328jet_model\DO328JET_Exterior_ltp_new.blend" > "C:\dev\do328jet\blender\tools\ck\ltp\_v095a_ltp_build.log" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\cb_r9\DO328JET_review_cb9.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\view\_view_rend2.py" -- "C:\dev\do328jet\blender\tools\ck\ltp\views_cb9.json" "C:\dev\do328jet\blender\review\cb_r9\after" > "C:\dev\do328jet\blender\review\cb_r9\_rend_after.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\ltp\_v095a_done.txt"
