@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set P=C:\dev\do328jet\_stage\paintkit_model_r3_previews
if exist %P%\pk_verify.done del %P%\pk_verify.done
%BL% -b --factory-startup C:\dev\do328jet\_stage\paintkit_model_r3\DO328JET_PaintKit_Model.blend --python C:\dev\do328jet\blender\tools\pkit\pk_model_verify.py -- %P% > %P%\pk_model_verify.log 2>&1
echo DONE > %P%\pk_verify.done
