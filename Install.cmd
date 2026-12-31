@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "PY="
for %%P in ("python" "py -3") do (
    if not defined PY (
        %%~P -I -c "import tkinter,sys;sys.exit(sys.version_info < (3,9))" >nul 2>&1
        if not errorlevel 1 set "PY=%%~P"
    )
)
if not defined PY (
    echo Install Python 3.11 or newer with Tcl/Tk and the Python launcher.
    echo Then run Install.cmd again.
    start "" "https://www.python.org/downloads/windows/"
    pause
    exit /b 1
)
%PY% -I install_book_tasks.py
if errorlevel 1 pause
popd
