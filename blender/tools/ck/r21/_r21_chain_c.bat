@echo off
if not exist "D:\do328_work\r21\fbx_c" mkdir "D:\do328_work\r21\fbx_c"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r20_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\r21\_r21_bagdoor_build.py" -- "D:\do328_work\blend\DO328JET_Exterior_r21c_tmp.blend" "D:\do328_work\r21\_r21c_build_result.json" 0.2975 > "D:\do328_work\r21\log_build_c.txt" 2>&1
if not exist "D:\do328_work\blend\DO328JET_Exterior_r21c_tmp.blend" goto end
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r21c_tmp.blend" --python "C:\dev\do328jet\blender\tools\skin\_fus_uvdump.py" -- "D:\do328_work\r21\fus_uvdump_r21c.npz" > "D:\do328_work\r21\log_uvdump_c.txt" 2>&1
copy /Y "D:\do328_work\r21\fus_uvdump_r21c.npz" "C:\dev\do328jet\_xfer\fus_uvdump_r21c.npz" > nul
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r21c_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\fus_tex\_fus_painter_fbx.py" -- "D:\do328_work\r21\fbx_c" > "D:\do328_work\r21\log_fbx_c.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r21c_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\fus_tex\_ext_occluders_fbx.py" -- "D:\do328_work\r21\fbx_c\EXT_OCCLUDERS_r21.fbx" > "D:\do328_work\r21\log_occ_c.txt" 2>&1
:end
echo done > "D:\do328_work\r21\_chain_c_done.txt"
