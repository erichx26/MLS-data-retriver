@echo off
echo --- Activating virtual environment and running script ---

REM Change to the script's directory
cd "%~dp0"

REM Activate the virtual environment
call ".\venv\Scripts\activate.bat"

REM Run the Python script
python batch_crmls_downloader.py

REM Deactivate the virtual environment (optional, but good practice)
call deactivate

echo --- Script finished or crashed. Press any key to exit. ---
pause