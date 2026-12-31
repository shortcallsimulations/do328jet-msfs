@echo off
if not exist "C:\dev\do328jet\blender\_export_r18test" mkdir "C:\dev\do328jet\blender\_export_r18test"
if not exist "C:\dev\do328jet\blender\tools\ck\pm\r18" mkdir "C:\dev\do328jet\blender\tools\ck\pm\r18"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_r18_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\bc\_b_export_bg.py" -- "C:\dev\do328jet\blender\_export_r18test" "C:\dev\do328jet\blender\tools\ck\pm\r18\_export_r18test_result.json" > "C:\dev\do328jet\blender\_export_r18test\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\_export_r18test\DONE.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\r18\_r18_check.py" > "C:\dev\do328jet\blender\tools\ck\pm\r18\_check.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\pm\r18\_check_done.txt"
