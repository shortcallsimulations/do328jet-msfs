@echo off
rem DO328JET v1.81 export chain (boot r2: pylon gap closed; was v1.79): main 14898e38 (= D:\do328_work\fa\boot_r1.blend: FA seat r1 + cockpit-doorway shift + r3 seat cushions,
rem main-door rail r2, door-jamb trim, de-ice boot roots) -> exporter tools\ck\v179\msfs_export_v179.py (repo 50813634 + BOOT_WING inner piece from 0.90) + repo texsets (1bea8a56)
rem -> exterior boot / skin / glass fix + sanitize + collision envelope r3e + node order of the shipped LOD00 (c28b3fc0) -> _stage\v179x\E0
rem -> interior sanitize + unweld -> _stage\v179x\int.  Nothing is deployed by this chain.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set MAIN=D:\do328_work\fa\boot_r1.blend
set W=D:\do328_work\v181
set X=D:\do328_work\export\_export_v181
set E=D:\do328_work\v181\exp181
set S=C:\dev\do328jet\_stage\v181x
set REF=D:\do328_work\deploy_backups\_deploy_v174_ice_backup\DO328JET_Exterior.gltf
set DO328_TEXSETS_JSON=C:\dev\do328jet\blender\tools\ext5\texsets_draft.json
if not exist %W% mkdir %W%
if not exist %S% mkdir %S%
if exist %W%\chain181.done del %W%\chain181.done
echo start > %W%\chain181.log
if exist %X% rmdir /S /Q %X%
mkdir %X%
%BL% -b %MAIN% --python %CK%\v111\_b_export_alt.py -- %X% %W%\_export_result_181.json C:\dev\do328jet\blender\msfs_export.py > %W%\log_export_181.txt 2>&1
if not exist %X%\DO328JET_Exterior.gltf goto fail
if not exist %X%\DO328JET_Interior.gltf goto fail
echo exported >> %W%\chain181.log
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
echo sanitized >> %W%\chain181.log
if exist %W%\inj_raw rmdir /S /Q %W%\inj_raw
mkdir %W%\inj_raw
%PY% %CK%\v167\inject_env.py %CK%\v167\envelope_r3e.npz %E%\DO328JET_Exterior.gltf %W%\inj_raw\DO328JET_Exterior.gltf > %W%\log_inject.txt 2>&1
if not exist %W%\inj_raw\DO328JET_Exterior.gltf goto fail
if exist %S%\E0 rmdir /S /Q %S%\E0
mkdir %S%\E0
%PY% %CK%\v170\node_reorder.py %REF% %W%\inj_raw\DO328JET_Exterior.gltf %S%\E0\DO328JET_Exterior.gltf > %W%\log_reorder.txt 2>&1
copy /Y %W%\inj_raw\DO328JET_Exterior.bin %S%\E0\DO328JET_Exterior.bin > nul
if not exist %S%\E0\DO328JET_Exterior.gltf goto fail
echo ALLDONE >> %W%\chain181.log
goto end
:fail
echo FAIL >> %W%\chain181.log
:end
echo DONE > %W%\chain181.done
