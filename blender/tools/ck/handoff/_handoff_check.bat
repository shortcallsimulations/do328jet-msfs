@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\handoff_v153\DO328JET_Interior_Handoff.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\handoff\handoff_check.py -- D:\do328_work\handoff_v153\handoff_check.json > D:\do328_work\handoff_v153\log_check.txt 2>&1
echo DONE > D:\do328_work\handoff_v153\check.done
