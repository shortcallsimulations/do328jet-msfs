@echo off
rem DO328JET v1.70 export chain - fan-blade unwrap r1b (the author 2026-11-14: "fan looks good"; sheet fan_unwrap_r1b.jpg; claude/fan_unwrap_status.md).
rem REVIEW COPY D:\do328_work\fan\fan_review_r1b.blend (= main 1de619b7 + new UV_TEX on ENG_Fan_L / _R) -> repo exporter (e8d678d5) +
rem repo texsets (e4be869a) -> exterior boot / skin / glass fix + sanitize (as v1.64), interior sanitize + unweld (check only, not deployed)
rem -> D:\do328_work\v170\exp170 -> + collision envelope r3e (tools\ck\v167\inject_env.py) -> C:\dev\do328jet\_stage\v170\pkg\model.
rem LOD01-06 are not rebuilt: they keep the shipped fan UVs, whose texels stay unchanged in the new ENG maps.  Nothing is deployed here.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set PY="C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set MAIN=D:\do328_work\fan\fan_review_r1b.blend
set W=D:\do328_work\v170
set X=D:\do328_work\export\_export_v170
set E=D:\do328_work\v170\exp170
set S=C:\dev\do328jet\_stage\v170
set DO328_TEXSETS_JSON=C:\dev\do328jet\blender\tools\ext5\texsets_draft.json
if not exist %W% mkdir %W%
if not exist %S%\pkg\model mkdir %S%\pkg\model
if exist %W%\chain170.done del %W%\chain170.done
echo start > %W%\chain170.log
if exist %X% rmdir /S /Q %X%
mkdir %X%
%BL% -b %MAIN% --python %CK%\v111\_b_export_alt.py -- %X% %W%\_export_result_170.json C:\dev\do328jet\blender\msfs_export.py > %W%\log_export_170.txt 2>&1
if not exist %X%\DO328JET_Exterior.gltf goto fail
echo exported >> %W%\chain170.log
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
%PY% %CK%\lin1\unweld.py %W%\san_int\DO328JET_Interior.gltf %E%\DO328JET_Interior.gltf > %W%\log_unweld.txt 2>&1
echo sanitized >> %W%\chain170.log
%PY% %CK%\v167\inject_env.py %CK%\v167\envelope_r3e.npz %E%\DO328JET_Exterior.gltf %S%\pkg\model\DO328JET_Exterior.gltf > %W%\log_inject.txt 2>&1
if not exist %S%\pkg\model\DO328JET_Exterior.gltf goto fail
echo ALLDONE >> %W%\chain170.log
goto end
:fail
echo FAIL >> %W%\chain170.log
:end
echo DONE > %W%\chain170.done
