@echo off
REM ============================================================
REM  Chay file nay TREN MAY WINDOWS de tao ra AutoTool.exe
REM  (chi can lam 1 lan)
REM ============================================================
cd /d "%~dp0"

echo [1/2] Cai cong cu (pyinstaller + pynput)...
py -m pip install --upgrade pyinstaller pynput 2>nul || python -m pip install --upgrade pyinstaller pynput
if errorlevel 1 (
    echo.
    echo LOI: Chua cai Python. Tai tai python.org va tich "Add Python to PATH".
    pause
    exit /b 1
)

echo.
echo [2/2] Dang dong goi thanh file .exe (cho 1-2 phut)...
py -m PyInstaller --onefile --windowed --name AutoTool --clean auto_tool.py 2>nul || python -m PyInstaller --onefile --windowed --name AutoTool --clean auto_tool.py

echo.
echo ============================================================
echo  XONG! File exe nam tai:  dist\AutoTool.exe
echo  Nhap dup file do la chay duoc (khong can cai Python nua).
echo ============================================================
pause
