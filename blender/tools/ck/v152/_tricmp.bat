@echo off
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set D=C:\dev\do328jet\blender\tools\ck\v152
set BK=D:\do328_work\deploy_backups\_deploy_v152_backup
set E=C:\dev\do328jet\_stage\v152\exp152
set P=C:\dev\msfs\DO328-Jet\Packages\shortcallsimulations-do-328-jet\SimObjects\Airplanes\Dornier328Jet\model
if exist %D%\tricmp.done del %D%\tricmp.done
%PY% %D%\tri_cmp.py %BK%\DO328JET_Interior.gltf %E%\DO328JET_Interior.gltf %D%\tricmp_src_151b_152.json > %D%\log_tricmp1.txt 2>&1
%PY% %D%\tri_cmp.py %E%\DO328JET_Interior.gltf %P%\DO328JET_Interior.gltf %D%\tricmp_src_built_152.json > %D%\log_tricmp2.txt 2>&1
echo DONE > %D%\tricmp.done
