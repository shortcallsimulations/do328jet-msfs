@echo off
rem DO328JET door r8c DEPLOY export (the author 2026-11-29 "you can deploy now"): the v1.99R2 chain on the r8c candidate fe19aa30 (= main after the
rem swap) with the repo exporter 6c2afbee (= v1.99CT p5c) and texsets_r8c.json (= repo afd5c475 + DOOR_MainArm_L in FUSELAGE) -> _stage\r8c\x.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set MAIN=D:\do328_work\doorrig\DO328JET_Exterior_doorrig_r8c.blend
set W=D:\do328_work\doorrig\chain8c
set X=D:\do328_work\export\_export_r8c
set E=D:\do328_work\doorrig\chain8c\exp
set S=C:\dev\do328jet\_stage\r8c\x
set REF=D:\do328_work\deploy_backups\_deploy_v174_ice_backup\DO328JET_Exterior.gltf
set DO328_TEXSETS_JSON=C:\dev\do328jet\_stage\r8c\texsets_r8c.json
if not exist %W% mkdir %W%
if not exist %S% mkdir %S%
if exist %W%\chain.done del %W%\chain.done
echo start > %W%\chain.log
if exist %X% rmdir /S /Q %X%
mkdir %X%
%BL% -b %MAIN% --python %CK%\v111\_b_export_alt.py -- %X% %W%\_export_result.json C:\dev\do328jet\blender\msfs_export.py > %W%\log_export.txt 2>&1
if not exist %X%\DO328JET_Exterior.gltf goto fail
if not exist %X%\DO328JET_Interior.gltf goto fail
echo exported >> %W%\chain.log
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
if exist %E% rmdir /S /Q %E%
mkdir %E%
%PY% %CK%\v1451\gltf_sanitize.py %W%\glassfix\DO328JET_Exterior.gltf %E%\DO328JET_Exterior.gltf > %W%\log_san_ext.txt 2>&1
if exist %W%\san_int rmdir /S /Q %W%\san_int
mkdir %W%\san_int
%PY% %CK%\v1451\gltf_sanitize.py %X%\DO328JET_Interior.gltf %W%\san_int\DO328JET_Interior.gltf > %W%\log_san_int.txt 2>&1
if exist %S%\int rmdir /S /Q %S%\int
mkdir %S%\int
%PY% %CK%\lin1\unweld.py %W%\san_int\DO328JET_Interior.gltf %S%\int\DO328JET_Interior.gltf > %W%\log_unweld.txt 2>&1
if not exist %S%\int\DO328JET_Interior.gltf goto fail
echo sanitized >> %W%\chain.log
if exist %W%\inj_raw rmdir /S /Q %W%\inj_raw
mkdir %W%\inj_raw
%PY% %CK%\v167\inject_env.py %CK%\v167\envelope_r3e.npz %E%\DO328JET_Exterior.gltf %W%\inj_raw\DO328JET_Exterior.gltf > %W%\log_inject.txt 2>&1
if not exist %W%\inj_raw\DO328JET_Exterior.gltf goto fail
if exist %S%\E0 rmdir /S /Q %S%\E0
mkdir %S%\E0
%PY% C:\dev\do328jet\tools\gse\node_reorder_v2.py %REF% %W%\inj_raw\DO328JET_Exterior.gltf %S%\E0\DO328JET_Exterior.gltf %W%\reorder_report.json > %W%\log_reorder.txt 2>&1
copy /Y %W%\inj_raw\DO328JET_Exterior.bin %S%\E0\DO328JET_Exterior.bin > nul
if not exist %S%\E0\DO328JET_Exterior.gltf goto fail
echo exported_E0 >> %W%\chain.log
%BL% -b --factory-startup --python-expr "g={}; exec(open(r'C:\dev\do328jet\_stage\r8c\_r8c_ext_chain.py', encoding='utf-8').read(), g)" > %W%\log_ext_chain.txt 2>&1
if not exist %S%\G1\DO328JET_Exterior.gltf goto fail
echo ALLDONE >> %W%\chain.log
goto end
:fail
echo FAIL >> %W%\chain.log
:end
echo DONE > %W%\chain.done
