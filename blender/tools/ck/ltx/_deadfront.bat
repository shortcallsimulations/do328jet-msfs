@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\ltx\deadfront_rend.py" -- "C:\dev\do328jet\blender\review\deadfront" > "C:\dev\do328jet\blender\tools\ck\ltx\_deadfront.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\ltx\_deadfront_done.txt"
