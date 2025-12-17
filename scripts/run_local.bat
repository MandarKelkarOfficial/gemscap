@echo off
SETLOCAL ENABLEEXTENSIONS

REM ============================================================
REM run_local.bat - Windows launcher
REM ============================================================

REM ------------------------
REM Configuration
REM ------------------------
SET FASTAPI_HOST=0.0.0.0
SET FASTAPI_PORT=8000
SET STREAMLIT_PORT=8501

ECHO.
ECHO Starting Quant Dev Prototype (Windows)
ECHO Press Ctrl+C in THIS window to stop Streamlit
ECHO.

REM ------------------------
REM Activate virtual environment (if exists)
REM ------------------------
IF EXIST "%CD%\..\.venv\Scripts\activate.bat" (
    ECHO Activating virtual environment...
    CALL "%CD%\..\.venv\Scripts\activate.bat"
) ELSE (
    ECHO No virtual environment found. Using system Python.
)

REM ------------------------
REM Kill existing processes on ports
REM ------------------------
ECHO.
ECHO Cleaning up ports %FASTAPI_PORT% and %STREAMLIT_PORT%...

FOR %%P IN (%FASTAPI_PORT% %STREAMLIT_PORT%) DO (
    FOR /F "tokens=5" %%A IN ('netstat -ano ^| findstr :%%P') DO (
        TASKKILL /PID %%A /F >NUL 2>&1
    )
)

REM ------------------------
REM Start FastAPI Backend
REM ------------------------
ECHO.
ECHO 1. Starting FastAPI Backend...

START "FastAPI Server" /MIN CMD /C ^
uvicorn backend.app:app --host %FASTAPI_HOST% --port %FASTAPI_PORT% --log-level info

ECHO Waiting 3 seconds...
PING 127.0.0.1 -n 4 >NUL

REM ------------------------
REM Start Data Ingestor
REM ------------------------
ECHO.
ECHO 2. Starting Binance Data Ingestor...

START "Ingest Worker" /MIN CMD /C ^
python backend\ingest.py

ECHO Waiting 5 seconds...
PING 127.0.0.1 -n 6 >NUL

REM ------------------------
REM Start Streamlit Frontend (FOREGROUND)
REM ------------------------
ECHO.
ECHO 3. Starting Streamlit Frontend
ECHO URL: http://localhost:%STREAMLIT_PORT%
ECHO.

streamlit run "..\frontend\streamlit_app.py" --server.port %STREAMLIT_PORT%

ECHO.
ECHO Streamlit stopped.
ECHO FastAPI and Ingestor may still be running in background.
ECHO.

ENDLOCAL
