@echo off
REM ============================================================
REM Lancement du téléchargeur audio et vidéo
REM Rédigé avec l'aide de l'IA Claude Haiku 5.5 (Anthropic)
REM Ne fermez pas cette fenêtre pendant l'utilisation.
REM ============================================================
cd /d "%~dp0"

REM Choisit la commande Python disponible (python ou py)
where python >nul 2>nul && (set PY=python) || (set PY=py)

REM Vérifie la bibliothèque nécessaire aux sites comme Dailymotion ; l’installe si elle manque
%PY% -c "import curl_cffi" >nul 2>nul || %PY% -m pip install -U curl_cffi
REM Met yt-dlp à jour (canal nightly, recommandé par yt-dlp pour YouTube) ; silencieux
%PY% -m pip install -U --pre yt-dlp >nul 2>nul

REM Ouvre la page dans le navigateur, quelques secondes après le démarrage
start "" cmd /c "timeout /t 3 >nul & start http://127.0.0.1:5000"

echo Serveur en cours. Pour arreter : Ctrl + C puis O.
%PY% app.py
pause
