import playwright
from playwright.sync_api import sync_playwright
import pandas as pd
import time
import random
import os
import sys
from datetime import datetime

# --- Configuration (Step 1) ---
BASE_EXPORT_DIR = "crmls_exports"
MASTER_CSV_FILENAME = "master_custom_search.csv"
BATCH_SIZE = 400
ITEMS_PER_PAGE = 100
SEARCH_PAGE_URL_IDENTIFIER = "matrix.crmls.org"
DEDUPLICATION_COLUMN_NAME = "MLS Number"

# --- User-Provided Selectors (Step 1) ---
SELECT_ALL_CHECKBOX_SELECTOR = "input[title='Check/Uncheck All on Page']"
NEXT_PAGE_BUTTON_SELECTOR = "a:has-text('Next')"
PREVIOUS_PAGE_BUTTON_SELECTOR = "a:has-text('Previous')"
BACK_TO_RESULTS_BUTTON_SELECTOR = "a:has-text('Back to Results')"
EXPORT_BUTTON_SELECTOR = "span.linkIcon.icon_export:has-text('Export')"
EXPORT_DROPDOWN_SELECTOR = "select#m_ddExport"
ERIC_FULL_OPTION_LABEL = "Eric-Full"
FINAL_EXPORT_BUTTON_SELECTOR = "a#m_btnExport"

# --- Helper Functions (Step 1) ---
def human_like_delay(short=False):
    """Introduces a random delay."""
    time.sleep(random.uniform(1, 2) if short else random.uniform(2, 4))


EXPORT_DIR = "" # This will be set dynamically

def create_export_directory():
    """Creates a timestamped directory for exports and sets EXPORT_DIR."""
    global EXPORT_DIR
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    EXPORT_DIR = os.path.join(BASE_EXPORT_DIR, timestamp)
    os.makedirs(EXPORT_DIR, exist_ok=True)

def get_downloaded_files():
    """Gets a list of downloaded CSV files."""
    return [os.path.join(EXPORT_DIR, f) for f in os.listdir(EXPORT_DIR) if f.endswith('.csv')]

def is_last_page(page, selector):
    """Checks for the 'disabled' attribute on the Next button."""
    next_button = page.query_selector(selector)
    if not next_button: return True
    if next_button.get_attribute('disabled') is not None: return True
    return False

# --- Main Application Logic (Step 1) ---
def main():
    create_export_directory()
    context = None
    try:
        with sync_playwright() as p:
            print("Connecting to the already running browser...")
            browser = p.chromium.connect_over_cdp("http://localhost:9222")
            context = browser.contexts[0]
            print("Successfully connected.")

            search_page = next((page for page in context.pages if SEARCH_PAGE_URL_IDENTIFIER in page.url), None)
            if not search_page:
                print(f"ERROR: Could not find a page with '{SEARCH_PAGE_URL_IDENTIFIER}' in the URL.")
                sys.exit(1)

            print(f"Found search page: {search_page.title()}")
            search_page.bring_to_front()

            total_pages_processed = 0
            while not search_page.is_closed():
                print(f"\\n--- Starting New Batch (Processed {total_pages_processed} pages so far) ---")

                # 1. Fast-forward to the correct starting page
                if total_pages_processed > 0:
                    print(f"Fast-forwarding to page {total_pages_processed + 1}...")
                    for i in range(total_pages_processed):
                        try:
                            print(f"  Navigating past page {i + 1}...")
                            if is_last_page(search_page, NEXT_PAGE_BUTTON_SELECTOR):
                                print("  Reached end of results during fast-forward.")
                                break
                            search_page.click(NEXT_PAGE_BUTTON_SELECTOR, timeout=10000)
                            search_page.wait_for_load_state('domcontentloaded')
                            human_like_delay(short=True)
                        except Exception as e:
                            print(f"  Could not fast-forward. Assuming end of results. Error: {e}")
                            break
                    else: # Only runs if the for loop completes without breaking
                        pass
                    if search_page.is_closed(): break

                # 2. Selection Loop
                print("Starting selection process for this batch...")
                pages_in_this_batch = 0
                is_final_batch = False
                for i in range(int(BATCH_SIZE / ITEMS_PER_PAGE)):
                    page_num_for_log = total_pages_processed + i + 1
                    try:
                        print(f"  Selecting items on page {page_num_for_log}...")
                        search_page.check(SELECT_ALL_CHECKBOX_SELECTOR, timeout=15000)
                        pages_in_this_batch += 1

                        if is_last_page(search_page, NEXT_PAGE_BUTTON_SELECTOR):
                            print("  Last page detected. This will be the final batch.")
                            is_final_batch = True
                            break

                        if i < (int(BATCH_SIZE / ITEMS_PER_PAGE) - 1):
                            search_page.click(NEXT_PAGE_BUTTON_SELECTOR)
                            search_page.wait_for_load_state('domcontentloaded')
                            human_like_delay(short=True)
                    except Exception as e:
                        print(f"  Error during selection on page {page_num_for_log}. Assuming end of results. Error: {e}")
                        is_final_batch = True
                        break

                if pages_in_this_batch == 0:
                    print("No pages were selected in this batch. Ending process.")
                    break

                # 3. Export Logic
                print(f"\\nInitiating export for {pages_in_this_batch * ITEMS_PER_PAGE} items...")
                try:
                    search_page.click(EXPORT_BUTTON_SELECTOR)
                    search_page.wait_for_selector(EXPORT_DROPDOWN_SELECTOR, timeout=15000)
                    search_page.select_option(EXPORT_DROPDOWN_SELECTOR, label=ERIC_FULL_OPTION_LABEL)
                    human_like_delay()
                    with search_page.expect_download(timeout=90000) as download_info:
                        search_page.click(FINAL_EXPORT_BUTTON_SELECTOR)
                        print("  Waiting for download...")
                    download = download_info.value
                    filename = f"export_{total_pages_processed + 1}_to_{total_pages_processed + pages_in_this_batch}.csv"
                    download.save_as(os.path.join(EXPORT_DIR, filename))
                    print(f"  Successfully downloaded: {filename}")
                except Exception as e:
                    print(f"CRITICAL ERROR during export: {e}")

                total_pages_processed += pages_in_this_batch

                # 4 & 5. Unselection Loop - SKIPS ON FINAL BATCH
                if not is_final_batch:
                    print("\\nStarting unselection process...")
                    try:
                        search_page.click(BACK_TO_RESULTS_BUTTON_SELECTOR, timeout=15000)
                        search_page.wait_for_load_state('domcontentloaded')
                        human_like_delay(short=True)

                        for i in range(pages_in_this_batch):
                            search_page.uncheck(SELECT_ALL_CHECKBOX_SELECTOR, timeout=15000)
                            if i < (pages_in_this_batch - 1):
                                search_page.click(PREVIOUS_PAGE_BUTTON_SELECTOR)
                                search_page.wait_for_load_state('domcontentloaded')
                                human_like_delay(short=True)
                    except Exception as e:
                        print(f"Error during unselection: {e}. Reloading page as a fallback.")
                        search_page.reload()
                else:
                    print("Final batch downloaded. Stopping process.")
                    break

    except Exception as e:
        print(f"\\n--- AN UNEXPECTED ERROR OCCURRED --- \\nERROR: {e}")
    finally:
        print("\\nScript finished. The browser can be closed.")

    # --- Data Merging & Export to XLSX ---
    print("\n--- Starting Data Merging and Export to XLSX ---")

    downloaded_files = get_downloaded_files()
    if not downloaded_files:
        print(f"No CSV files found in '{EXPORT_DIR}'. Nothing to merge.")
        return

    print(f"Found {len(downloaded_files)} CSV files to merge.")

    df_list = []
    for f in downloaded_files:
        try:
            df = pd.read_csv(f)
            df_list.append(df)
            print(f"  - Read {os.path.basename(f)} ({len(df)} rows)")
        except Exception as e:
            print(f"  - ERROR: Could not read {os.path.basename(f)}. Skipping. Reason: {e}")

    if not df_list:
        print("Could not read any of the CSV files. Aborting merge.")
        return

    master_df = pd.concat(df_list, ignore_index=True)
    print(f"\nSuccessfully combined all files. Total rows before deduplication: {len(master_df)}")

    if DEDUPLICATION_COLUMN_NAME in master_df.columns:
        initial_rows = len(master_df)
        master_df.drop_duplicates(subset=[DEDUPLICATION_COLUMN_NAME], keep='first', inplace=True)
        final_rows = len(master_df)
        print(f"Deduplicated data on column '{DEDUPLICATION_COLUMN_NAME}'. Removed {initial_rows - final_rows} duplicates.")
    else:
        print(f"WARNING: Deduplication column '{DEDUPLICATION_COLUMN_NAME}' not found. Skipping deduplication.")

    print(f"Total rows after deduplication: {len(master_df)}")

    # Generate a timestamp for the filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    master_csv_filename = f"master_custom_search_{timestamp}.csv"
    master_csv_path = os.path.join(EXPORT_DIR, master_csv_filename)
    try:
        master_df.to_csv(master_csv_path, index=False)
        print(f"\nSuccessfully saved merged and deduplicated data to: {os.path.abspath(master_xlsx_path)}")
    except Exception as e:
        print(f"\nCRITICAL ERROR: Could not save the final XLSX file. Reason: {e}")
        print("Your data is not lost. The individual CSV files are still in the 'crmls_exports' directory.")

if __name__ == "__main__":
    main()
