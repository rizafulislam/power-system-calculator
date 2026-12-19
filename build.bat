@echo off
REM Build the app and installer on your own Windows laptop (optional - GitHub can do this for you).
REM Needs: Python 3.10+ (python.org) and, for the installer, Inno Setup 6 (jrsoftware.org).

cd /d "%~dp0"
echo === Installing build tools ===
python -m pip install -r requirements-dev.txt || goto :error

echo === Running tests ===
python -m pytest -q || goto :error

echo === Building the app with PyInstaller ===
python -m PyInstaller --noconfirm --clean --windowed --name PowerSystemCalculator ^
  --icon assets\icon.ico --add-data "assets;assets" main.py || goto :error

for /f %%v in ('python -c "import powercalc; print(powercalc.__version__)"') do set VERSION=%%v

set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist %ISCC% set ISCC="%LocalAppData%\Programs\Inno Setup 6\ISCC.exe"
if exist %ISCC% (
  echo === Building the installer ===
  %ISCC% /DMyAppVersion=%VERSION% installer.iss || goto :error
  echo.
  echo Done. Installer: dist\PowerSystemCalculator-Setup-%VERSION%.exe
) else (
  echo.
  echo Inno Setup not found, so no installer was made.
  echo The app itself is ready: dist\PowerSystemCalculator\PowerSystemCalculator.exe
)
pause
exit /b 0

:error
echo.
echo Build failed - see the messages above.
pause
exit /b 1
