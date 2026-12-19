@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYEXE=.venv\Scripts\python.exe"
if not exist "%PYEXE%" (
  python -m venv .venv
  if errorlevel 1 goto failure
)
if not exist ".venv\geofire-requirements.txt" goto install
fc /b "requirements.txt" ".venv\geofire-requirements.txt" >nul
if errorlevel 1 goto install
"%PYEXE%" -c "import streamlit,streamlit_folium,scipy,openpyxl,pymysql,pandas,plotly,requests,folium,tomllib" 2>nul
if not errorlevel 1 goto run
:install
"%PYEXE%" -m pip install -r requirements.txt
if errorlevel 1 goto failure
copy /y "requirements.txt" ".venv\geofire-requirements.txt" >nul
:run
echo GeoFire-DSS - http://localhost:8504
"%PYEXE%" -m streamlit run GeoFire_TR.py --server.port 8504 --server.address 127.0.0.1 --browser.serverAddress localhost --server.headless false
if errorlevel 1 goto failure
exit /b 0
:failure
echo Python 3.12+, internet ve 8504 portunu kontrol edin. Ayrinti icin KURULUM.txt dosyasina bakin.
pause
exit /b 1
