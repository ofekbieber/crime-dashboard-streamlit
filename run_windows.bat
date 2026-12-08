@echo off
rem Runs the dashboard on this computer only: http://localhost:8501
rem Nothing is uploaded or published, and other computers on the network cannot open it.
rem First run: creates a Python environment in .venv and installs requirements.txt (a few minutes).
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" goto run

set "PY="
py -3.12 --version >nul 2>nul && set "PY=py -3.12"
if not defined PY (py -3.13 --version >nul 2>nul && set "PY=py -3.13")
if not defined PY (python --version >nul 2>nul && set "PY=python")
if not defined PY goto nopython

echo First run: creating the Python environment and installing the packages (a few minutes)...
%PY% -m venv .venv || goto failed
".venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed

:run
echo.
echo The dashboard opens in your browser at http://localhost:8501
echo To stop it: close this window, or press Ctrl+C here.
echo.
start "" cmd /c "timeout /t 6 >nul & start http://localhost:8501"
".venv\Scripts\python.exe" -m streamlit run app.py --server.address localhost --server.port 8501 --server.headless true
goto end

:nopython
echo Python 3.12 was not found.
echo Install it from https://www.python.org/downloads/ - on the first screen tick "Add python.exe to PATH" - then run this file again.
pause
goto end

:failed
echo Installing the packages failed - see the message above.
echo Check that Python is version 3.12 or 3.13 (python --version), delete the .venv folder, and run this file again.
pause

:end
