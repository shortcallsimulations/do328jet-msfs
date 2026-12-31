@echo off
rem DO328JET v1.64 TEST EXPORT chain (gear-door insides, set GEAR_DOORS): the REVIEW COPY gdr_review_r1 (= main 3ee3fbdf + UV_TEX2)
rem -> exporter copy tools\ck\v164\msfs_export_v164.py (+ M_TEX_GEAR_DOORS / TEXSETS2) with the candidate texsets_v164.json -> _stage\v164\exp164.
rem Nothing is deployed by this chain.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set MAIN=D:\do328_work\gdr\gdr_review_r1.blend
set W=D:\do328_work\v164d
set X=D:\do328_work\export\_export_v164
set S=C:\dev\do328jet\_stage\v164
set DO328_TEXSETS_JSON=C:\dev\do328jet\blender\tools\ck\v164\texsets_v164.json
if not exist %W% mkdir %W%
if not exist %S% mkdir %S%
if exist %W%\chain164d.done del %W%\chain164d.done
echo start > %W%\chain164d.log
if exist %X% rmdir /S /Q %X%
mkdir %X%
%BL% -b %MAIN% --python %CK%\v111\_b_export_alt.py -- %X% %W%\_export_result_164.json %CK%\v164\msfs_export_v164.py > %W%\log_export_164.txt 2>&1
if not exist %X%\DO328JET_Interior.gltf goto fail
echo exported >> %W%\chain164d.log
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
if exist %S%\exp164 rmdir /S /Q %S%\exp164
mkdir %S%\exp164
%PY% %CK%\v1451\gltf_sanitize.py %W%\glassfix\DO328JET_Exterior.gltf %S%\exp164\DO328JET_Exterior.gltf > %W%\log_san_ext.txt 2>&1
if exist %W%\san_int rmdir /S /Q %W%\san_int
mkdir %W%\san_int
%PY% %CK%\v1451\gltf_sanitize.py %X%\DO328JET_Interior.gltf %W%\san_int\DO328JET_Interior.gltf > %W%\log_san_int.txt 2>&1
%PY% %CK%\lin1\unweld.py %W%\san_int\DO328JET_Interior.gltf %S%\exp164\DO328JET_Interior.gltf > %W%\log_unweld.txt 2>&1
echo ALLDONE >> %W%\chain164d.log
goto end
:fail
echo FAIL >> %W%\chain164d.log
:end
echo DONE > %W%\chain164d.done
