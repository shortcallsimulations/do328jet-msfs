@echo off
if exist C:\dev\do328jet\blender\tools\ck\v153\diag0.done del C:\dev\do328jet\blender\tools\ck\v153\diag0.done
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\v153\sq_diag.py -- C:\dev\do328jet\_stage\v153\diag0 m0 C:\dev\do328jet\blender\tools\ck\v153\views_sq.json all id,idns,look > C:\dev\do328jet\blender\tools\ck\v153\log_diag0.txt 2>&1
echo DONE > C:\dev\do328jet\blender\tools\ck\v153\diag0.done
