@echo off
echo Installing what AIO Player needs...
python -m pip install --upgrade mutagen pywebview
if errorlevel 1 (
  echo.
  echo That did not work. Check that Python is installed with "Add python.exe to PATH" ticked.
) else (
  echo.
  echo Done. Now double-click "AIO Player.pyw".
)
pause
