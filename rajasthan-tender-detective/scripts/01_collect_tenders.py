import os
import time
import re
from playwright.sync_api import sync_playwright

SAVE_DIR = "data_raw/html"
os.makedirs(SAVE_DIR, exist_ok=True)
TARGET_COUNT = 75

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(viewport={"width": 1400, "height": 900})
        page = context.new_page()

        print("1. Opening eProc Rajasthan Tender Status page...")
        page.goto("https://eproc.rajasthan.gov.in/nicgep/app?page=WebTenderStatusLists&service=page", timeout=60000)

        print("\n>>> YOUR TURN (Takes 15 seconds):")
        print("   a) Select Tender Status = 'AOC', Dates, Category = 'Works'")
        print("   b) Type Captcha and click 'Search'")
        input("\n>>> Press ENTER here once the results table is visible...")

        collected = 0
        page_num = 1

        while collected < TARGET_COUNT:
            # Find the exact <td> cells that hold a Tender ID (e.g. 2026_WDSC_596697_1)
            tid_cells = page.locator("td").filter(has_text=re.compile(r"^\s*\d{4}_[A-Za-z0-9]+_\d+_\d+\s*$"))
            row_count = tid_cells.count()

            if row_count == 0:
                print("No Tender ID cells found on this page.")
                break

            print(f"\n--- Page {page_num}: Found {row_count} tenders ---")

            for i in range(row_count):
                if collected >= TARGET_COUNT:
                    break

                tid_cells = page.locator("td").filter(has_text=re.compile(r"^\s*\d{4}_[A-Za-z0-9]+_\d+_\d+\s*$"))
                cell = tid_cells.nth(i)
                tender_id = cell.inner_text().strip()

                out_path = os.path.join(SAVE_DIR, f"{tender_id}.html")
                if os.path.exists(out_path):
                    print(f"  [Skip] Already saved {tender_id}")
                    collected += 1
                    continue

                print(f"  [{collected+1}/{TARGET_COUNT}] Opening {tender_id}...")
                # Go up to the parent <tr> of that cell and click its magnifying glass link
                parent_row = cell.locator("xpath=..")
                parent_row.locator("a").last.click()
                page.wait_for_load_state("networkidle")
                time.sleep(2)

                # Click 'Click link to view the all stage summary Details'
                all_stage_link = page.locator("a:has-text('all stage summary'), a:has-text('All Stage Summary'), a#DirectLink_0")
                if all_stage_link.count() > 0:
                    with context.expect_page() as popup_info:
                        all_stage_link.first.click()
                    summary_page = popup_info.value
                    summary_page.wait_for_load_state("networkidle")
                    time.sleep(1.5)

                    with open(out_path, "w", encoding="utf-8") as f:
                        f.write(summary_page.content())
                    print(f"     -> Saved {out_path}")
                    summary_page.close()
                else:
                    with open(out_path, "w", encoding="utf-8") as f:
                        f.write(page.content())
                    print(f"     -> Saved stage page {out_path}")

                collected += 1

                # Click 'Back' to return to results table
                back_btn = page.locator("a:has-text('Back'), input[value='Back']")
                if back_btn.count() > 0:
                    back_btn.first.click()
                    page.wait_for_load_state("networkidle")
                    time.sleep(2.5)

            next_btn = page.locator("a:has-text('Next')")
            if next_btn.count() > 0 and collected < TARGET_COUNT:
                print("Moving to Next page...")
                next_btn.first.click()
                page.wait_for_load_state("networkidle")
                time.sleep(3)
                page_num += 1
            else:
                break

        print(f"\nDone! Collected {collected} Rajasthan tender files in '{SAVE_DIR}'.")
        browser.close()

if __name__ == "__main__":
    run()
