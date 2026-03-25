@echo off
echo Launching Chrome with remote debugging enabled on port 9222.
echo Please use this browser window to log in and navigate to the search results page.
echo.

REM Path to your Chrome executable. If this path is incorrect,
REM please right-click your Chrome shortcut, go to Properties, and copy the "Target" path here.
set CHROME_PATH="C:\Program Files\Google\Chrome\Application\chrome.exe"

REM Path to a dedicated user profile for this task. This keeps your main Chrome profile separate.
set USER_DATA_PATH="%~dp0\playwright_user_data"

echo Starting Chrome...
start "Chrome for Automation" %CHROME_PATH% --remote-debugging-port=9222 --user-data-dir=%USER_DATA_PATH%

echo.
echo Chrome has been launched. Once you have the search results open in a tab, you can run the 'run_crmls_downloader.bat' script.
pause
