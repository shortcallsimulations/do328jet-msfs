@echo off
"%USERPROFILE%\AppData\Local\GitHubDesktop\app-3.6.7\resources\app\git\cmd\git.exe" -C "C:\dev\do328jet" -c http.postBuffer=524288000 push origin traffic-weather > "D:\do328_work\v112\_push_v112.log" 2>&1
echo done > "D:\do328_work\v112\_push_v112_done.txt"
