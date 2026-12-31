@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v111\_v111_bootview.py" -- "C:\dev\do328jet\blender\_v110view\model_v111\DO328JET_Exterior.gltf" "C:\dev\do328jet\blender\review\v111boots\test" "C:\dev\do328jet\blender\tools\ck\v111\boot_test_states.json" > "C:\dev\do328jet\blender\tools\ck\v111\_bootview.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v111\_bootview_done.txt"
