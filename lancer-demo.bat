@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Document Knowledge Assistant ===
docker info >nul 2>&1
if errorlevel 1 (
  echo Docker Desktop n'est pas demarre. Ouvre Docker Desktop, attends "Engine running", puis relance ce fichier.
  pause
  exit /b 1
)
echo Construction et demarrage... Le premier lancement prend 5 a 10 minutes.
docker compose up -d --build
if errorlevel 1 (
  echo Erreur pendant le demarrage. Copie le message ci-dessus et envoie-le.
  pause
  exit /b 1
)
echo Attente de l'interface...
:wait
powershell -NoProfile -Command "try { Invoke-WebRequest http://localhost:8501 -UseBasicParsing -TimeoutSec 3 | Out-Null; exit 0 } catch { exit 1 }"
if errorlevel 1 (
  timeout /t 3 >nul
  goto wait
)
start http://localhost:8501
echo.
echo Demo ouverte dans le navigateur : http://localhost:8501
echo La premiere question peut prendre 1 minute (telechargement du modele).
echo Pour arreter la demo : double-clique sur arreter-demo.bat
pause
