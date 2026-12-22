@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv || goto fail
)
if not exist ".venv\installed" (
  .venv\Scripts\python.exe -m pip install --only-binary=:all: cryptography pywin32 || goto fail
  echo ready>.venv\installed
)
start "" ".venv\Scripts\pythonw.exe" island.pyw
exit /b
:fail
echo Install Python 3.12 with the Windows launcher and Tk, check internet access and retry.
pause
