@echo off
rem DO328JET exit handle housing hdl r1 (proposal) on v1.51 (D:\do328_work\v151\v151.blend) (handle stays red, v1.51 atlas).  NOT deployed.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set W=D:\do328_work\exhdl
set S=C:\dev\do328jet\_stage\exhdl\rend1
if not exist %W% mkdir %W%
if not exist %S% mkdir %S%
%BL% -b D:\do328_work\v151\v151.blend --factory-startup --python %CK%\exitpl\build_hdlhousing_r1.py -- save %W%\hdl_r1.blend %W%\hdl_r1.json > %W%\log_hdl_r1.txt 2>&1
%BL% -b D:\do328_work\v151\v151.blend --factory-startup --python %CK%\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps %S% now %CK%\exitpl\views_hdl.json hdlR_close,hdlL_close,hdlR_low,exitR_view,exitL_view own_int_cablong_cablight_simamb > %W%\log_r_now.txt 2>&1
%BL% -b %W%\hdl_r1.blend --factory-startup --python %CK%\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps %S% r1 %CK%\exitpl\views_hdl.json all own_int_cablong_cablight_simamb > %W%\log_r_r1.txt 2>&1
%BL% -b %W%\hdl_r1.blend --factory-startup --python %CK%\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps %S% r1open %CK%\exitpl\views_hdl.json exitR_view,exitL_view own_int_cablong_cablight_simamb_anim20-80-20 > %W%\log_r_open.txt 2>&1
echo DONE > %W%\hdl_r1.done
