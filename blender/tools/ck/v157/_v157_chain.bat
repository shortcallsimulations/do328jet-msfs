@echo off
rem DO328JET v1.57 REVIEW chain: audit r1 copy + v157_build (door UVs r5, radome gap, reflectors, dorsal normals) -> exporter copy (lens) -> _stage\v157\exp_r1.  Nothing deployed.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set MAIN=D:\do328_work\v157\v157_review.blend
set W=D:\do328_work\v157x
set X=D:\do328_work\export\_export_v157r
set S=C:\dev\do328jet\_stage\v157
if not exist %W% mkdir %W%
if not exist %S% mkdir %S%
if exist %W%\chain157.done del %W%\chain157.done
echo start > %W%\chain157.log
if exist %X% rmdir /S /Q %X%
mkdir %X%
%BL% -b %MAIN% --python %CK%\v111\_b_export_alt.py -- %X% %W%\_export_result_157.json %CK%\v157\msfs_export_v157.py > %W%\log_export_157.txt 2>&1
if not exist %X%\DO328JET_Interior.gltf goto fail
echo exported >> %W%\chain157.log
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
if exist %S%\exp_r1 rmdir /S /Q %S%\exp_r1
mkdir %S%\exp_r1
%PY% %CK%\v1451\gltf_sanitize.py %W%\glassfix\DO328JET_Exterior.gltf %S%\exp_r1\DO328JET_Exterior.gltf > %W%\log_san_ext.txt 2>&1
if exist %W%\san_int rmdir /S /Q %W%\san_int
mkdir %W%\san_int
%PY% %CK%\v1451\gltf_sanitize.py %X%\DO328JET_Interior.gltf %W%\san_int\DO328JET_Interior.gltf > %W%\log_san_int.txt 2>&1
%PY% %CK%\lin1\unweld.py %W%\san_int\DO328JET_Interior.gltf %S%\exp_r1\DO328JET_Interior.gltf > %W%\log_unweld.txt 2>&1
echo ALLDONE >> %W%\chain157.log
goto end
:fail
echo FAIL >> %W%\chain157.log
:end
echo DONE > %W%\chain157.done
