@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\ltp\ltp_build.py" -- "C:\dev\do328jet\blender\review\ltp_r1\DO328JET_review_ltp.blend" > "C:\dev\do328jet\blender\review\ltp_r1\_build.log" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\ltp_r1\DO328JET_review_ltp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\view\_view_rend.py" -- "C:\dev\do328jet\blender\tools\ck\ltp\views_ltp.json" "C:\dev\do328jet\blender\review\ltp_r1\after" > "C:\dev\do328jet\blender\review\ltp_r1\_rend_after.log" 2>&1
echo done > "C:\dev\do328jet\blender\review\ltp_r1\_chain2_done.txt"
