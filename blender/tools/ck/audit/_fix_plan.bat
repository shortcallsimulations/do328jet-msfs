@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\blender\tools\ck\audit\fix_plan.py -- C:\dev\do328jet\blender\tools\ck\audit\fix_plan_r1.json > C:\dev\do328jet\blender\tools\ck\audit\_fix_plan_log.txt 2>&1
echo DONE > C:\dev\do328jet\blender\tools\ck\audit\_fix_plan.done
