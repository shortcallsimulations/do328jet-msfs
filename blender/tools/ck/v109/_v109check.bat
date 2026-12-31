@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v109\_v109_check.py" -- "C:\dev\do328jet\blender\_export_v109test" "C:\dev\do328jet\blender\tools\ck\v109\_v109test_check_result.json" > "C:\dev\do328jet\blender\tools\ck\v109\_check.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v109\_check_done.txt"
