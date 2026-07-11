@echo off
REM Nhap dup file nay de mo Auto Tool tren Windows
cd /d "%~dp0"
py -m pip install --quiet pynput 2>nul || python -m pip install --quiet pynput 2>nul
py auto_tool.py 2>nul || python auto_tool.py
pause
