@echo off
"%USERPROFILE%\AppData\Local\GitHubDesktop\app-3.6.7\resources\app\git\cmd\git.exe" -C "C:\dev\do328jet" -c http.postBuffer=524288000 push origin traffic-weather > "C:\dev\do328jet\blender\tools\ck\v113\_push_v113.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v113\_push_v113_done.txt"
