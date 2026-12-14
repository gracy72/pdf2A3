@echo off
rem ============================================================
rem  pdf2A3 - launcher
rem  Uruchamia aplikacje bez okna konsoli (pythonw.exe).
rem ============================================================
setlocal
cd /d "%~dp0"

set "SCRIPT=%~dp0pdf2a3.py"
set "PYW="
set "PY="

for %%P in (pythonw.exe) do if not defined PYW set "PYW=%%~$PATH:P"
for %%P in (python.exe) do if not defined PY set "PY=%%~$PATH:P"

if defined PYW (
    start "" "%PYW%" "%SCRIPT%"
    goto :eof
)
if defined PY (
    start "" "%PY%" "%SCRIPT%"
    goto :eof
)
if exist "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" (
    start "" "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" "%SCRIPT%"
    goto :eof
)

echo Nie znaleziono Pythona (pythonw.exe / python.exe) w PATH.
echo Zainstaluj Python 3.9+ oraz biblioteke PyMuPDF:  pip install pymupdf
pause
endlocal
