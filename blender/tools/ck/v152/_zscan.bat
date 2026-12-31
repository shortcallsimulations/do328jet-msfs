@echo off
if exist C:\dev\do328jet\blender\tools\ck\v152\zscan.done del C:\dev\do328jet\blender\tools\ck\v152\zscan.done
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\v152\zscan.py -- C:\dev\do328jet\blender\tools\ck\v152\zscan_main.json > C:\dev\do328jet\blender\tools\ck\v152\log_zscan.txt 2>&1
echo DONE > C:\dev\do328jet\blender\tools\ck\v152\zscan.done
