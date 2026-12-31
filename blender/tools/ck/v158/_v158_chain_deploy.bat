@echo off
rem DO328JET v1.58 DEPLOY chain (the author: "Looks incredible deploy" 2026-11-13): main = 9066298c (gbe_review_r6 = 7e01e9af + UV_TEX on the
rem GEAR_BAYS / ENGINE objects, swapped with _v112_swap.py, backup D:\do328_work\deploy_backups\_main_pre_v158) -> REPO exporter (M_TEX_GEAR_BAYS / M_TEX_ENGINE, 187d6803) -> _stage\v158\exp158.  Nothing is deployed by this chain.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\v158d
set X=D:\do328_work\export\_export_v158
set S=C:\dev\do328jet\_stage\v158
if not exist %W% mkdir %W%
if not exist %S% mkdir %S%
if exist %W%\chain158d.done del %W%\chain158d.done
echo start > %W%\chain158d.log
if exist %X% rmdir /S /Q %X%
mkdir %X%
%BL% -b %MAIN% --python %CK%\v111\_b_export_alt.py -- %X% %W%\_export_result_158.json C:\dev\do328jet\blender\msfs_export.py > %W%\log_export_158.txt 2>&1
if not exist %X%\DO328JET_Interior.gltf goto fail
echo exported >> %W%\chain158d.log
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
if exist %S%\exp158 rmdir /S /Q %S%\exp158
mkdir %S%\exp158
%PY% %CK%\v1451\gltf_sanitize.py %W%\glassfix\DO328JET_Exterior.gltf %S%\exp158\DO328JET_Exterior.gltf > %W%\log_san_ext.txt 2>&1
if exist %W%\san_int rmdir /S /Q %W%\san_int
mkdir %W%\san_int
%PY% %CK%\v1451\gltf_sanitize.py %X%\DO328JET_Interior.gltf %W%\san_int\DO328JET_Interior.gltf > %W%\log_san_int.txt 2>&1
%PY% %CK%\lin1\unweld.py %W%\san_int\DO328JET_Interior.gltf %S%\exp158\DO328JET_Interior.gltf > %W%\log_unweld.txt 2>&1
echo ALLDONE >> %W%\chain158d.log
goto end
:fail
echo FAIL >> %W%\chain158d.log
:end
echo DONE > %W%\chain158d.done
