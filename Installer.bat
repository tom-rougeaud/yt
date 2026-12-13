@echo off
REM ============================================================
REM Installation (une seule fois) du téléchargeur audio et vidéo
REM Rédigé avec l'aide de l'IA Claude Haiku 5.5 (Anthropic)
REM ============================================================
cd /d "%~dp0"

REM Choisit la commande Python disponible (python ou py)
where python >nul 2>nul && (set PY=python) || (set PY=py)

echo [1/4] Installation de Flask et yt-dlp...
%PY% -m pip install -U flask
%PY% -m pip install -U --pre "yt-dlp[default,curl-cffi]" yt-dlp-ejs
if errorlevel 1 (
    echo.
    echo ERREUR : Python semble absent. Installez-le depuis python.org
    echo et cochez "Add Python to PATH", puis relancez ce fichier.
    pause
    exit /b 1
)

echo.
echo [2/4] Verification de FFmpeg...
where ffmpeg >nul 2>nul
if errorlevel 1 (
    echo FFmpeg absent, installation avec winget...
    winget install --id Gyan.FFmpeg -e
    echo.
    echo Fermez cette fenetre, puis relancez Lancer.bat.
) else (
    echo FFmpeg est deja installe.
)

echo.
echo [3/4] Verification de Deno (moteur JavaScript recommande pour YouTube)...
where deno >nul 2>nul
if errorlevel 1 (
    echo Deno absent, installation avec winget...
    winget install --id DenoLand.Deno -e
)

echo.
echo [4/4] Creation de l'icone sur le Bureau...
REM Le chemin passe par une variable d'environnement : il peut contenir une apostrophe
set "APPDIR=%~dp0"
powershell -NoProfile -Command "$d=$env:APPDIR; $s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'YT-DL-TR.lnk')); $s.TargetPath=(Join-Path $d 'Lancer.bat'); $s.WorkingDirectory=$d; $s.IconLocation=(Join-Path $d 'icone.ico'); $s.Description='YT-DL-TR, téléchargeur audio et vidéo'; $s.Save()"

echo.
echo Installation terminee. Une icone "YT-DL-TR" est sur le Bureau.
pause
