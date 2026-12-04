@echo off
rem Startet den Kennungs-Helfer mit Administratorrechten (noetig zum Mithoeren).
net session >nul 2>&1 || (powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs" & exit /b)
cd /d "%~dp0"
python finde_kennung.py
pause
