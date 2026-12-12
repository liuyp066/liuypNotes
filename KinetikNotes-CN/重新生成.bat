@echo off
chcp 65001 >nul
title Kinetik Notes 汉化 - 重新生成
echo.
echo   按 zh-CN.json 重新生成 KinetikNotes.zh-CN.exe ...
echo.
echo   基准文件：KinetikNotes.en.exe（3.0.1 英文编译版）
echo.
python "%~dp0localize.py" --source "%~dp0KinetikNotes.en.exe" --output "%~dp0KinetikNotes.zh-CN.exe"
echo.
pause
