@echo off
echo start > "C:\dev\do328jet\blender\tools\ck\v095\_lift2_started.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v095\ltx_lift_bg.py" -- "C:\dev\do328jet_model\DO328JET_Exterior_lift2_new.blend" 0.5 > "C:\dev\do328jet\blender\tools\ck\v095\_lift2_build.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v095\_lift2_done.txt"
