@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python C:\dev\do328jet\blender\tools\livery\_liv_view2.py -- D:\do328_work\livery6_view\r2\model\DO328JET_Exterior.gltf C:\dev\do328jet\_stage\livery6\view_r2 r2 hero_lh,side_lh,nac_lh,pylon_rh,pylon_aft_rh,lip_lh,title_lh,band_lh,nose_low_lh 100 > C:\dev\do328jet\_stage\livery6\view_r2\log_r2.txt 2>&1
echo r2 >> C:\dev\do328jet\_stage\livery6\view_r2\chain.log
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python C:\dev\do328jet\blender\tools\livery\_liv_view2.py -- D:\do328_work\livery6_view\r1\model\DO328JET_Exterior.gltf C:\dev\do328jet\_stage\livery6\view_r2 r1 hero_lh,side_lh,nac_lh,pylon_rh,pylon_aft_rh,lip_lh,title_lh,band_lh,nose_low_lh 100 > C:\dev\do328jet\_stage\livery6\view_r2\log_r1.txt 2>&1
echo r1 >> C:\dev\do328jet\_stage\livery6\view_r2\chain.log
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python C:\dev\do328jet\blender\tools\livery\_liv_view2.py -- D:\do328_work\livery6_view\def\model\DO328JET_Exterior.gltf C:\dev\do328jet\_stage\livery6\view_r2 def lip_lh,nac_lh,pylon_rh 100 > C:\dev\do328jet\_stage\livery6\view_r2\log_def.txt 2>&1
echo def >> C:\dev\do328jet\_stage\livery6\view_r2\chain.log
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python C:\dev\do328jet\blender\tools\livery\_liv_view2.py -- D:\do328_work\livery6_view\def0\model\DO328JET_Exterior.gltf C:\dev\do328jet\_stage\livery6\view_r2 def0 lip_lh,nac_lh,pylon_rh 100 > C:\dev\do328jet\_stage\livery6\view_r2\log_def0.txt 2>&1
echo def0 >> C:\dev\do328jet\_stage\livery6\view_r2\chain.log
echo DONE > C:\dev\do328jet\_stage\livery6\view_r2\render.done
