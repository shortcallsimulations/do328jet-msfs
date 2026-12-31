@echo off
echo start > "C:\dev\do328jet\blender\tools\ck\ltp\_v095b_started.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\ltp\cb_build9.py" -- "C:\dev\do328jet_model\DO328JET_Exterior_cb_new.blend" > "C:\dev\do328jet\blender\tools\ck\ltp\_v095b_cb_build.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\ltp\_v095b_done.txt"
