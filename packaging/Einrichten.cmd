@echo off
setlocal
pushd "%~dp0" || exit /b 1
echo Fozzys Media Organizer - Windows x64
echo Download: Python.org, PyPI, NuGet. SHA-256 verification required.
if exist "App\ready.txt" goto start
set "PSModulePath=%SystemRoot%\System32\WindowsPowerShell\v1.0\Modules"
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $p=[IO.Path]::GetFullPath('App\python.zip'); Invoke-WebRequest -UseBasicParsing -Uri 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip' -OutFile $p; if (([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($p)))).Replace('-','') -ne '4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3') {throw 'SHA-256'}; Expand-Archive -LiteralPath $p -DestinationPath 'App\win' -Force; Remove-Item -LiteralPath $p; Set-Content -LiteralPath 'App\win\python312._pth' -Encoding Ascii -Value @('python312.zip','.','..')"
if errorlevel 1 goto failed
App\win\python.exe -B -X utf8 App\runtime.py
if errorlevel 1 goto failed
App\win\python.exe -B -c "import start,rawpy,pillow_heif,pymediainfo;assert pymediainfo.MediaInfo.can_parse()"
if errorlevel 1 goto failed
App\FFmpeg\ffmpeg.exe -version >nul
if errorlevel 1 goto failed
echo OK>App\ready.txt
:start
start "" "Fozzys Media Organizer.exe"
popd
exit /b 0
:failed
echo Einrichtung fehlgeschlagen / Setup failed
pause
popd
exit /b 1
