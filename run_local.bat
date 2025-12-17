@echo off
SETLOCAL ENABLEEXTENSIONS

REM ============================================================
REM run_all.bat
REM Starts:
REM 1) Binance Ingestor (background)
REM 2) FastAPI Backend (background)
REM 3) Streamlit Frontend (foreground)
REM ============================================================

ECHO.
ECHO ============================================
ECHO Real-Time Cointegration Analytics Dashboard
ECHO ============================================
ECHO.
ECHO Press Ctrl+C to stop the Streamlit frontend.
ECHO Ingestor and Backend will continue running.
ECHO.

REM ------------------------------------------------
REM Activate virtual environment if present
REM ------------------------------------------------
IF EXIST ".venv\Scripts\activate.bat" (
    ECHO Activating virtual environment...
    CALL .venv\Scripts\activate.bat
) ELSE (
    ECHO No virtual environment found. Using system Python.
)

REM ------------------------------------------------
REM 1. Start Data Ingestion (BACKGROUND)
REM ------------------------------------------------
ECHO.
ECHO [1/3] Starting Binance Data Ingestor...

START "Binance Ingestor" /MIN CMD /C ^
python backend\ingest.py

ECHO Waiting 5 seconds for ingestion to initialize...
PING 127.0.0.1 -n 6 >NUL

REM ------------------------------------------------
REM 2. Start FastAPI Backend (BACKGROUND)
REM ------------------------------------------------
ECHO.
ECHO [2/3] Starting FastAPI Backend...

START "FastAPI Backend" /MIN CMD /C ^
python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000

ECHO Waiting 3 seconds for API startup...
PING 127.0.0.1 -n 4 >NUL

REM ------------------------------------------------
REM 3. Start Streamlit Frontend (FOREGROUND)
REM ------------------------------------------------
ECHO.
ECHO [3/3] Starting Streamlit Frontend...
ECHO Open browser at: http://localhost:8501
ECHO.

streamlit run frontend\streamlit_app.py

REM ------------------------------------------------
REM Exit Note
REM ------------------------------------------------
ECHO.
ECHO Streamlit stopped.
ECHO Backend and Ingestor may still be running.
ECHO Close their windows or stop them via Task Manager.
ECHO.

ENDLOCAL
