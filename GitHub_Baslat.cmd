@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".git" goto local
where git >nul 2>&1 || goto local
git branch --show-current | findstr /x /c:"main" >nul || goto local
git remote get-url origin | findstr /i /l /x /c:"https://github.com/Hurmanl/GeoFire-DSS.git" /c:"https://github.com/Hurmanl/GeoFire-DSS" >nul || goto local
git diff --quiet HEAD -- || goto modified
set "GIT_TERMINAL_PROMPT=0"
echo GitHub kontrol ediliyor...
git -c http.lowSpeedLimit=1 -c http.lowSpeedTime=10 fetch --no-tags origin main || goto local
git merge-base --is-ancestor HEAD FETCH_HEAD || goto modified
git diff --quiet HEAD FETCH_HEAD -- && goto run
echo Yeni surum bulundu:
git --no-pager log --oneline -5 HEAD..FETCH_HEAD
choice /C EH /N /M "Guncelleme uygulansin mi? [E] Evet  [H] Hayir "
if not "%ERRORLEVEL%"=="1" goto run
git merge --ff-only FETCH_HEAD || goto modified
goto run
:modified
echo Yerel degisiklikler veya farkli bir gecmis var. Dosyalar korunuyor.
goto run
:local
echo GitHub kontrolu atlandi. Yerel surum kullaniliyor.
:run
call "%~dp0Turkiye_Baslat.cmd"
exit /b %ERRORLEVEL%
