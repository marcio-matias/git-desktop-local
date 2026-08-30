@echo off
setlocal

cd /d "%~dp0"

echo Instalando dependencias...
python -m pip install -r requirements.txt
if errorlevel 1 goto erro

echo Verificando o ambiente grafico...
python verificar_ambiente_build.py
if errorlevel 1 goto ambiente_invalido

echo Gerando o executavel...
python -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --windowed ^
    --name GitDesktopLocal ^
    app.py
if errorlevel 1 goto erro

echo.
echo Executavel criado em:
echo %CD%\dist\GitDesktopLocal.exe
pause
exit /b 0

:ambiente_invalido
echo.
echo O executavel nao foi gerado para evitar um arquivo que nao abre.
echo Reinstale ou repare o Python habilitando a opcao Tcl/Tk e execute este arquivo novamente.
pause
exit /b 1

:erro
echo.
echo Nao foi possivel gerar o executavel.
pause
exit /b 1
