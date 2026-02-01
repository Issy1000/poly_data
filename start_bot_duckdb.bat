@echo off
echo ================================================================================
echo Polymarket Trading Bot Launcher - DuckDB Optimized Version
echo ================================================================================
echo.

REM 检查虚拟环境
if exist ".venv\Scripts\activate.bat" (
    echo [OK] Activating virtual environment...
    call .venv\Scripts\activate.bat
) else (
    echo [WARNING] Virtual environment not found, using system Python
)

echo.
echo Starting DuckDB optimized bot...
echo This version is optimized for large CSV files (GB+)
echo Press Ctrl+C to stop
echo.

python polymarket_trading_bot_duckdb.py

pause
