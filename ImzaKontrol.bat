@echo off
cd /d "%~dp0"
if "%~1"=="" (
 echo PDF dosyasini ImzaKontrol.bat uzerine surukleyin.
) else (
 ".venv\Scripts\python.exe" verify.py "%~1"
)
pause
