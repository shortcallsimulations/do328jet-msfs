@echo off
set B="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set S="C:\dev\do328jet\blender\tools\ck\v128\_v128_rend.py"
%B% -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python %S% -- "D:\do328_work\v128\rend" now > "D:\do328_work\v128\log_rend_now.txt" 2>&1
%B% -b "D:\do328_work\blend\DO328JET_Exterior_v128_new.blend" --factory-startup --python %S% -- "D:\do328_work\v128\rend" new > "D:\do328_work\v128\log_rend_new.txt" 2>&1
