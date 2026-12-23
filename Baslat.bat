@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto deps
where py >nul 2>nul
if errorlevel 1 (
 python -m venv .venv
) else (
 py -3 -m venv .venv
)
if errorlevel 1 goto fail
:deps
if exist ".venv\installed-v3" goto run
".venv\Scripts\python.exe" -m pip install --no-index --find-links=wheels -r requirements.txt
if errorlevel 1 ".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo OK > ".venv\installed-v3"
:run
".venv\Scripts\python.exe" app.py
pause
exit /b
:fail
echo Kurulum tamamlanamadi. Python 3.12 ve internet baglantisini kontrol edin.
pause
