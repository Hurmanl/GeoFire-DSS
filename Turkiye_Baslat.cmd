@echo off
cd /d "%~dp0"
if not exist "GeoFire_TR.py" goto missing
if not exist ".venv\Scripts\python.exe" goto missing
if not exist "risk_analysis.py" goto missing
echo GeoFire Turkiye - http://localhost:8504
".venv\Scripts\python.exe" -m streamlit run "GeoFire_TR.py" --server.port 8504 --server.address localhost --server.headless false
pause
exit /b
:missing
echo ZIP dosyasini acin. Turkiye_Baslat.cmd ve GeoFire_TR.py dosyalarini KDS proje klasorunde app.py yanina kopyalayin.
pause
