@echo off
rem GSE texture review renders r3b (before / after) on the UV r2 review copy (nothing saved)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=C:\dev\do328jet\_stage\gse_tex\tex_r3b
if not exist %O% mkdir %O%
del %O%\view.done 2>nul
%BL% -b D:\do328_work\gse_tex\gse_uv_r2.blend --python C:\dev\do328jet\tools\gse\gse_tex_view.py -- C:\dev\do328jet\_stage\gse_tex\final_r3b %O% all 100 > %O%\log_view.txt 2>&1
echo DONE > %O%\view.done
