@echo off
setlocal
title Rofpalys - install
set "SRC=%~dp0"
set "DEST=%LOCALAPPDATA%\Programs\Rofpalys"
if /i "%~1"=="/uninstall" goto uninstall

echo.
echo  Rofpalys for Windows - install for this user (no administrator needed)
echo  Program folder : %DEST%
echo  Shortcuts      : Start menu + Desktop
echo.
if not exist "%SRC%Rofpalys.exe" ( echo  Rofpalys.exe is not next to this file. Unzip the whole folder first. & goto fail )
if not exist "%DEST%" mkdir "%DEST%"
copy /y "%SRC%Rofpalys.exe" "%DEST%\" >nul || ( echo  Could not copy Rofpalys.exe. Is Rofpalys open? Close it and run this again. & goto fail )
if exist "%SRC%rofpalys.ico" copy /y "%SRC%rofpalys.ico" "%DEST%\" >nul
if exist "%SRC%rofpalys-server.txt" copy /y "%SRC%rofpalys-server.txt" "%DEST%\" >nul
powershell -NoProfile -ExecutionPolicy Bypass -Command "$w=New-Object -ComObject WScript.Shell; foreach($d in @([Environment]::GetFolderPath('Programs'),[Environment]::GetFolderPath('Desktop'))){ $l=$w.CreateShortcut((Join-Path $d 'Rofpalys.lnk')); $l.TargetPath='%DEST%\Rofpalys.exe'; $l.WorkingDirectory='%DEST%'; $l.IconLocation='%DEST%\rofpalys.ico'; $l.Description='Rofpalys - music from your own phone'; $l.Save() }" || ( echo  Could not make the shortcuts. You can still open "%DEST%\Rofpalys.exe". & goto fail )
echo.
echo  Done. Open "Rofpalys" from the Start menu or the Desktop.
echo.
pause
exit /b 0

:uninstall
echo.
echo  Removing Rofpalys from this user ...
del /q "%USERPROFILE%\Desktop\Rofpalys.lnk" 2>nul
del /q "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Rofpalys.lnk" 2>nul
if exist "%DEST%" rmdir /s /q "%DEST%"
set "ANS=N"
set /p "ANS=Also forget the saved server address and the app's own browser data? (y/N) "
if /i "%ANS%"=="y" rmdir /s /q "%APPDATA%\Rofpalys" 2>nul
echo  Done.
pause
exit /b 0

:fail
echo.
pause
exit /b 1
