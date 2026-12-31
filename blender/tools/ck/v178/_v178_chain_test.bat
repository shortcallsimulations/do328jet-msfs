@echo off
rem DO328JET v1.78 TEST EXPORT chain (cabin placards CAB_DECALS + texture sets CAB_FLOOR / CAB_CARGO + entrance floor option A):
rem the FINAL review copy cabdec_v178_final.blend (= main 8e99b8c2 + entr_fix A3 + cabdec_build r7 + cargo_build r5 + M_CabDecal tex props)
rem -> exporter copy tools\ck\v178\msfs_export_v178.py (+ M_TEX_CAB_FLOOR / M_TEX_CAB_CARGO) with the candidate texsets_v178.json
rem -> exterior boot / skin / glass fix + sanitize (comparison only: the deployed exterior is the v1.77 variant TEST and stays),
rem    interior sanitize + unweld -> _stage\v178\exp178.  Nothing is deployed by this chain.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set MAIN=D:\do328_work\cabdec\cabdec_v178_final.blend
set W=D:\do328_work\v178
set X=D:\do328_work\export\_export_v178
set S=C:\dev\do328jet\_stage\v178
set DO328_TEXSETS_JSON=C:\dev\do328jet\blender\tools\ck\v178\texsets_v178.json
if not exist %W% mkdir %W%
if not exist %S% mkdir %S%
if exist %W%\chain178.done del %W%\chain178.done
echo start > %W%\chain178.log
if exist %X% rmdir /S /Q %X%
mkdir %X%
%BL% -b %MAIN% --python %CK%\v111\_b_export_alt.py -- %X% %W%\_export_result_178.json %CK%\v178\msfs_export_v178.py > %W%\log_export_178.txt 2>&1
if not exist %X%\DO328JET_Interior.gltf goto fail
echo exported >> %W%\chain178.log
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
if exist %W%\exp178 rmdir /S /Q %W%\exp178
mkdir %W%\exp178
%PY% %CK%\v1451\gltf_sanitize.py %W%\glassfix\DO328JET_Exterior.gltf %W%\exp178\DO328JET_Exterior.gltf > %W%\log_san_ext.txt 2>&1
if exist %W%\san_int rmdir /S /Q %W%\san_int
mkdir %W%\san_int
%PY% %CK%\v1451\gltf_sanitize.py %X%\DO328JET_Interior.gltf %W%\san_int\DO328JET_Interior.gltf > %W%\log_san_int.txt 2>&1
if exist %S%\exp178 rmdir /S /Q %S%\exp178
mkdir %S%\exp178
%PY% %CK%\lin1\unweld.py %W%\san_int\DO328JET_Interior.gltf %S%\exp178\DO328JET_Interior.gltf > %W%\log_unweld.txt 2>&1
if not exist %S%\exp178\DO328JET_Interior.gltf goto fail
echo ALLDONE >> %W%\chain178.log
goto end
:fail
echo FAIL >> %W%\chain178.log
:end
echo DONE > %W%\chain178.done
