@echo off
chcp 65001 >nul
title Kinetik Notes 汉化 - 还原
echo.
echo   正在从备份还原英文原版...
echo.
python "%~dp0localize.py" --restore
echo.
pause
