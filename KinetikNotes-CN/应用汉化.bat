@echo off
chcp 65001 >nul
title Kinetik Notes 汉化 - 应用
echo.
echo   正在备份原版并应用简体中文汉化...
echo.
python "%~dp0localize.py" --source "%~dp0KinetikNotes.en.exe" --install
if errorlevel 1 (
  echo.
  echo   [失败] 未找到 Python 3。也可以直接使用本目录下已生成的
  echo   KinetikNotes.zh-CN.exe ，把它复制到上一级目录并改名即可。
)
echo.
pause
