@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion

set "ROOT=C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
set "SCRIPTS_DIR=%ROOT%\scripts"
set "INJECT_DIR=%SCRIPTS_DIR%\inject"
set "AJUSTES_DIR=%SCRIPTS_DIR%\ajustes"
set "OFFLINE_DIR=%ROOT%\offline"

cd /d "%ROOT%"

echo ============================================================================
echo   ATALAIA 3 v6.x SAAS + OFFLINE USB — ORGANIZADOR MODULAR DE SCRIPTS
echo   Diretorio Raiz: %ROOT%
echo ============================================================================
echo.

:: 1. Garante a estrutura de diretorios padrao
if not exist "%SCRIPTS_DIR%" mkdir "%SCRIPTS_DIR%"
if not exist "%INJECT_DIR%" mkdir "%INJECT_DIR%"
if not exist "%AJUSTES_DIR%" mkdir "%AJUSTES_DIR%"
if not exist "%OFFLINE_DIR%" mkdir "%OFFLINE_DIR%"
if not exist "%ROOT%\sql" mkdir "%ROOT%\sql"

:: 2. Move scripts inject*.py para scripts\inject\
echo [1/4] Organizando scripts de injecao (inject*.py) em scripts\inject\...
for %%F in ("%ROOT%\inject*.py" "%SCRIPTS_DIR%\inject*.py") do (
    if exist "%%~fF" (
        move /Y "%%~fF" "%INJECT_DIR%\" >nul
        echo   - Movido: %%~nxF
    )
)

:: 3. Move scripts aj*.py para scripts\ajustes\
echo [2/4] Organizando scripts de ajuste (aj*.py) em scripts\ajustes\...
for %%F in ("%ROOT%\aj*.py" "%SCRIPTS_DIR%\aj*.py") do (
    if exist "%%~fF" (
        move /Y "%%~fF" "%AJUSTES_DIR%\" >nul
        echo   - Movido: %%~nxF
    )
)

:: Copia aj*.py da pasta offline\ caso existam la, preservando backup
for %%F in ("%OFFLINE_DIR%\aj*.py") do (
    if exist "%%~fF" (
        copy /Y "%%~fF" "%AJUSTES_DIR%\" >nul
        echo   - Sincronizado de offline\: %%~nxF
    )
)

:: Mantem offline1.py acessivel tanto em scripts\ quanto em offline\
if exist "%SCRIPTS_DIR%\offline1.py" (
    copy /Y "%SCRIPTS_DIR%\offline1.py" "%OFFLINE_DIR%\offline1.py" >nul
)

:: 4. Sincroniza este organizar.bat dentro de scripts\
if /I not "%~f0"=="%SCRIPTS_DIR%\organizar.bat" (
    copy /Y "%~f0" "%SCRIPTS_DIR%\organizar.bat" >nul
)

echo [3/4] Inventario atualizado:
echo   - Pasta Inject : %INJECT_DIR%
dir /b "%INJECT_DIR%\*.py" 2>nul
echo   - Pasta Ajustes: %AJUSTES_DIR%
dir /b "%AJUSTES_DIR%\*.py" 2>nul
echo.

:MENU
echo ============================================================================
echo   ESCOLHA UMA ACAO:
echo   [1] Apenas organizar pastas (Concluido - Sair)
echo   [2] Executar TODOS os scripts em scripts\inject\ (em ordem)
echo   [3] Executar TODOS os scripts em scripts\ajustes\ (em ordem)
echo   [4] Executar APENAS o ajuste mais recente (aj8.py)
echo ============================================================================
set /p "OP=Digite a opcao [1-4]: "

if "%OP%"=="1" goto END
if "%OP%"=="2" goto RUN_INJECTS
if "%OP%"=="3" goto RUN_AJUSTES
if "%OP%"=="4" goto RUN_LATEST
echo Opcao invalida.
goto MENU

:RUN_INJECTS
echo.
echo [EXEC] Executando todos os scripts em %INJECT_DIR%...
for /f "delims=" %%F in ('dir /b /on "%INJECT_DIR%\inject*.py" 2^>nul') do (
    echo ----------------------------------------------------------------------------
    echo [RODANDO] %%F
    python "%INJECT_DIR%\%%F"
    if errorlevel 1 (
        echo [ERRO] Falha ao executar %%F. Abortando sequencia.
        pause
        exit /b 1
    )
)
echo [OK] Todos os scripts de inject foram executados!
goto END

:RUN_AJUSTES
echo.
echo [EXEC] Executando todos os scripts em %AJUSTES_DIR%...
for /f "delims=" %%F in ('dir /b /on "%AJUSTES_DIR%\aj*.py" 2^>nul') do (
    echo ----------------------------------------------------------------------------
    echo [RODANDO] %%F
    python "%AJUSTES_DIR%\%%F"
    if errorlevel 1 (
        echo [ERRO] Falha ao executar %%F. Abortando sequencia.
        pause
        exit /b 1
    )
)
echo [OK] Todos os scripts de ajuste foram executados!
goto END

:RUN_LATEST
echo.
if exist "%AJUSTES_DIR%\aj8.py" (
    echo [RODANDO] aj8.py...
    python "%AJUSTES_DIR%\aj8.py"
) else (
    echo [AVISO] aj8.py ainda nao foi criado em %AJUSTES_DIR%\.
)
goto END

:END
echo.
echo [FINALIZADO] Estrutura organizada em %ROOT%.
pause