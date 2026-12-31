@echo off
rem DO328JET v1.56 chain (the author: "deploy" on gear_doors_livery_r2, 2026-11-12): main = v1.55 f8d8df29 + gear-door UV_TEX / tex_slots,
rem hyd-door belly seal faces + hyd-door corner faces -> skin (tools\ck\v156\v156_build.py -> 0ac61c3e, swapped with _v112_swap.py, backup
rem D:\do328_work\deploy_backups\_main_pre_v156).  Repo exporter now has the tex_slots rule.  Same steps as _v155_chain.bat.  Nothing is deployed by this chain.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\v156x
set X=D:\do328_work\export\_export_v156
set S=C:\dev\do328jet\_stage\v156
if not exist %W% mkdir %W%
if not exist %S% mkdir %S%
if exist %W%\chain156.done del %W%\chain156.done
echo start > %W%\chain156.log
if exist %X% rmdir /S /Q %X%
mkdir %X%
%BL% -b %MAIN% --python %CK%\v111\_b_export_alt.py -- %X% %W%\_export_result_156.json C:\dev\do328jet\blender\msfs_export.py > %W%\log_export_156.txt 2>&1
if not exist %X%\DO328JET_Interior.gltf goto fail
echo exported >> %W%\chain156.log
if exist %W%\bootfix rmdir /S /Q %W%\bootfix
mkdir %W%\bootfix
%PY% %CK%\v121\boot_skin_fix.py %X%\DO328JET_Exterior.gltf %W%\bootfix\DO328JET_Exterior.gltf > %W%\log_post0.txt 2>&1
if exist %W%\skinbind rmdir /S /Q %W%\skinbind
mkdir %W%\skinbind
%PY% %CK%\v122\skin_bind_fix.py %W%\bootfix\DO328JET_Exterior.gltf %W%\skinbind\DO328JET_Exterior.gltf > %W%\log_post1.txt 2>&1
if exist %W%\glassfix rmdir /S /Q %W%\glassfix
mkdir %W%\glassfix
%PY% %CK%\v122\glass_fix.py %W%\skinbind\DO328JET_Exterior.gltf %W%\glassfix\DO328JET_Exterior.gltf > %W%\log_post2.txt 2>&1
copy /Y %W%\skinbind\DO328JET_Exterior.bin %W%\glassfix\DO328JET_Exterior.bin > nul
if exist %S%\exp156 rmdir /S /Q %S%\exp156
mkdir %S%\exp156
%PY% %CK%\v1451\gltf_sanitize.py %W%\glassfix\DO328JET_Exterior.gltf %S%\exp156\DO328JET_Exterior.gltf > %W%\log_san_ext.txt 2>&1
if exist %W%\san_int rmdir /S /Q %W%\san_int
mkdir %W%\san_int
%PY% %CK%\v1451\gltf_sanitize.py %X%\DO328JET_Interior.gltf %W%\san_int\DO328JET_Interior.gltf > %W%\log_san_int.txt 2>&1
%PY% %CK%\lin1\unweld.py %W%\san_int\DO328JET_Interior.gltf %S%\exp156\DO328JET_Interior.gltf > %W%\log_unweld.txt 2>&1
echo ALLDONE >> %W%\chain156.log
goto end
:fail
echo FAIL >> %W%\chain156.log
:end
echo DONE > %W%\chain156.done
