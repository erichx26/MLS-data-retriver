# Project Summary: CRMLS Batch Downloader

## Project Goal
To create a robust Python script that automates the batch-downloading of real estate data from the CRMLS Matrix platform, which is heavily protected against standard automation. The script uses Playwright for browser control and Pandas for data processing.

## Current Status
The script is fully functional and successfully performs the entire workflow:
1.  Connects to a user-managed browser session.
2.  Identifies the correct search results tab.
3.  Paginates through all results, selecting 400 listings at a time.
4.  Executes the multi-step export process to download a CSV for each batch.
5.  Loops until all pages have been processed.
6.  Merges all downloaded CSVs into a single master XLSX file, deduplicates the data, and saves it with a timestamped filename.

## Core Architecture & Workflow
Initial attempts at direct automation were blocked by the website's security, which prevented the script from reliably controlling new tabs. The final, successful architecture is a two-step process that separates manual user actions from the automated script.

**Step 1: User Launches and Prepares the Browser**
- The user double-clicks `launch_browser.bat`.
- This opens a special instance of Chrome with a dedicated user profile and remote debugging enabled.
- The user manually logs in, navigates through any necessary menus, and arrives at the property search results page.

**Step 2: User Executes the Automation Script**
- While the browser from Step 1 is still open, the user double-clicks `run_crmls_downloader.bat`.
- The Python script (`batch_crmls_downloader.py`) does **not** launch a new browser. Instead, it uses Playwright's `connect_over_cdp` feature to connect to the already-running Chrome instance.
- The script finds the correct tab by looking for `matrix.crmls.org` in the URL and takes control to begin the automated downloading process.

## Key Files
- `launch_browser.bat`: Launches Chrome in a special debugging mode for the user to log in manually.
- `run_crmls_downloader.bat`: Activates the virtual environment and runs the main Python script.
- `batch_crmls_downloader.py`: The core Python script containing all the Playwright and Pandas logic.
- `requirements.txt`: Lists all Python dependencies, including `playwright` and `openpyxl`.
- `venv/`: The Python virtual environment for project dependencies.
- `crmls_exports/`: The directory where temporary batch CSVs are saved and the final XLSX output is stored.
- `playwright_user_data/`: Directory for Playwright's persistent browser user data. This directory is automatically created and managed by Playwright. If moved or deleted, it will be recreated on the next browser launch.
- `master_custom_search_YYYYMMDD_HHMMSS.xlsx`: The final, merged, deduplicated, and timestamped output file in XLSX format.

## Next Steps & Known Issues
- **CSS Selectors:** The selectors for the export process might need to be updated if the CRMLS website's code changes in the future. They are all located at the top of the Python script for easy access.
- **Virtual Environment (venv) Issues after Moving:** If the project directory (including `venv/`) is moved, the virtual environment may become corrupted, leading to `ModuleNotFoundError` issues. To resolve this:
    1.  Navigate to the project directory: `cd "C:\Users\erich\OneDrive\AI\MLS data retriver"`
    2.  Delete the old `venv` directory: `rm -rf venv`
    3.  Create a new virtual environment: `python -m venv venv`
    4.  Activate the new virtual environment: `.\venv\Scripts\activate.bat`
    5.  Reinstall dependencies: `pip install -r requirements.txt`
    6.  Install Playwright browser binaries: `playwright install`
- **Playwright Browser Binaries:** Ensure `playwright install` is run after `pip install -r requirements.txt` to download the necessary browser binaries for Playwright to function. This step is only needed once after installing playwright.