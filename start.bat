@echo off
TITLE Auto-Shorts Launcher
ECHO ==========================================
ECHO    INICIANDO SISTEMA AUTO-SHORTS AI
ECHO ==========================================

:: --- CONFIGURAÇÕES ---
SET "CONDA_ACTIVATE=C:\Users\Teddy\miniconda3\Scripts\activate.bat"
SET "PROJECT_DIR=c:\R1\auto-shorts-local"
SET "REDIS_DIR=c:\Redis"
SET "ENV_NAME=auto-shorts"

:: FORÇA O LOG APARECER NA HORA
SET PYTHONUNBUFFERED=1

:: ------------------------------------------

ECHO 1. Iniciando Banco de Dados (Redis)...
start "1-REDIS-DATABASE" cmd /k "cd /d %REDIS_DIR% && redis-server.exe"

timeout /t 3 /nobreak >nul

ECHO 2. Iniciando Trabalhador GPU (Celery)...
:: MUDANÇA CRÍTICA: Usando '-P solo' para forçar a execução imediata no Windows
start "2-WORKER-GPU" cmd /k "call %CONDA_ACTIVATE% && conda activate %ENV_NAME% && cd /d %PROJECT_DIR% && celery -A app.worker.celery_app worker --loglevel=info -P solo --without-mingle --without-gossip"
timeout /t 2 /nobreak >nul

ECHO 3. Iniciando Servidor Web (API)...
start "3-WEBSITE-API" cmd /k "call %CONDA_ACTIVATE% && conda activate %ENV_NAME% && cd /d %PROJECT_DIR% && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

ECHO.
ECHO Sistema Online.
timeout /t 5 /nobreak >nul
start http://localhost:8000

EXIT