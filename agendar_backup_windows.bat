@echo off
REM Script para agendar backup automático no Windows
REM Execute como Administrador

echo ========================================
echo AGENDADOR DE BACKUP AUTOMATICO
echo ========================================
echo.

REM Obter o caminho do diretório atual
set SCRIPT_DIR=%~dp0
set PYTHON_SCRIPT=%SCRIPT_DIR%backup_automatico.py

echo Caminho do script: %PYTHON_SCRIPT%
echo.

REM Verificar se o arquivo existe
if not exist "%PYTHON_SCRIPT%" (
    echo ERRO: Arquivo backup_automatico.py nao encontrado!
    echo Certifique-se de que o arquivo esta na mesma pasta deste script.
    pause
    exit /b 1
)

REM Criar tarefa agendada
echo Criando tarefa agendada para executar todos os dias as 19:00...
echo.

schtasks /create /tn "BackupSistemaEstoque" /tr "python \"%PYTHON_SCRIPT%\"" /sc daily /st 19:00 /f

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================
    echo BACKUP AGENDADO COM SUCESSO!
    echo ========================================
    echo.
    echo O backup sera executado automaticamente:
    echo - Todos os dias as 19:00
    echo - Nome da tarefa: BackupSistemaEstoque
    echo.
    echo Para verificar: Abra o "Agendador de Tarefas" do Windows
    echo Para desabilitar: Execute desagendar_backup_windows.bat
    echo.
) else (
    echo.
    echo ERRO ao criar tarefa agendada!
    echo Certifique-se de executar como Administrador.
    echo.
)

pause