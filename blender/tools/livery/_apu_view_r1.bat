@echo off
rem APU soot review r1: before (v157b_def / v157_mem roots = deployed maps) and after (apu_def / apu_mem = + soot overlay)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set S=C:\dev\do328jet\blender\tools\livery\_apu_view.py
set R=D:\do328_work\gd_view
set O=C:\dev\do328jet\_stage\apu\view_r1
if not exist %O% mkdir %O%
if exist %O%\_done.txt del %O%\_done.txt
%BL% -b --factory-startup --python %S% -- %R%\v157b_def\model\DO328JET_Exterior.gltf %O% def_before all 100 > %O%\_log_db.txt 2>&1
%BL% -b --factory-startup --python %S% -- %R%\apu_def\model\DO328JET_Exterior.gltf %O% def_after all 100 > %O%\_log_da.txt 2>&1
%BL% -b --factory-startup --python %S% -- %R%\v157_mem\model\DO328JET_Exterior.gltf %O% mem_before all 100 > %O%\_log_mb.txt 2>&1
%BL% -b --factory-startup --python %S% -- %R%\apu_mem\model\DO328JET_Exterior.gltf %O% mem_after all 100 > %O%\_log_ma.txt 2>&1
echo DONE > %O%\_done.txt
