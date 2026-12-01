@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
pushd "%~dp0.." || exit /b 1

set "PYTHON_EXE=_python\python.exe"
if exist "%PYTHON_EXE%" goto executar
if exist "_python\" goto incompleto

set "PYTHON_EXE="
for /f "delims=" %%I in ('""%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "infraestrutura\localizar_python.ps1""') do set "PYTHON_EXE=%%I"
if defined PYTHON_EXE if exist "%PYTHON_EXE%" goto executar

echo Python x64 3.10 ou mais recente com Tcl/Tk nao foi encontrado.
goto orientar

:incompleto
echo A pasta _python do pacote portatil esta incompleta.

:orientar
echo Baixe COMPARADOR_PORTATIL_WINDOWS_64.zip em:
echo https://github.com/PortugalArthur/comparador-parametros-cobre-newave/releases
echo Extraia todo o ZIP e mantenha a pasta _python junto aos atalhos.
set "CODIGO=1"
goto encerrar

:executar
"%PYTHON_EXE%" -E -s -X utf8 "infraestrutura\iniciar.py" %*
set "CODIGO=%ERRORLEVEL%"

:encerrar
popd
if not "%CODIGO%"=="0" pause
exit /b %CODIGO%
