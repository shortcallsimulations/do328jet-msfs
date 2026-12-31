@echo off
rem Exterior registration r1: background build on the main -> review copy D:\do328_work\reg1\reg_r1.blend (+ .json); main never saved
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\reg
set W=D:\do328_work\reg1
if not exist %W% mkdir %W%
if exist %W%\_build_done.txt del %W%\_build_done.txt
if exist %W%\reg_r1.blend.json del %W%\reg_r1.blend.json
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\reg_build_r1.py -- %W%\reg_r1.blend %T%\reg_plates_r1.json A > %W%\_build_log.txt 2>&1
echo DONE > %W%\_build_done.txt
