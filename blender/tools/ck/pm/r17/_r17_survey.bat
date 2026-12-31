@echo off
if not exist "C:\dev\do328jet\blender\review\pm\r17_survey" mkdir "C:\dev\do328jet\blender\review\pm\r17_survey"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\_pm_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\pm\r17\pm_r17_survey.json" > "C:\dev\do328jet\blender\tools\ck\pm\r17\_pm_r17_survey.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\pm\r17\_survey_done.txt"
