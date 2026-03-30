"""
Upload danang_hotels.csv to a specific Google Sheet using OAuth.

Setup (one-time):
    1. Go to https://console.cloud.google.com/apis/credentials
    2. Create project (if needed), enable Google Sheets API + Google Drive API
    3. Click "Create Credentials" > "OAuth client ID"
       - Application type: "Desktop app"
       - Name: anything (e.g. "sheets-uploader")
    4. Download the JSON file
    5. Save it as: credentials/client_secret.json
    6. Run: python upload_to_sheet.py
       (Browser opens for Google login on first run only)

Usage:
    python upload_to_sheet.py
"""

import csv
import logging
import os
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

SPREADSHEET_ID = "16sMZYBtm1uIxz3eOUAMJ-zoKCwFVTcyUYjTPL4MKQD0"
CSV_FILE = "danang_hotels.csv"
CLIENT_SECRET = os.path.join(os.path.dirname(__file__), "credentials", "client_secret.json")
TOKEN_FILE = os.path.join(os.path.dirname(__file__), "credentials", "authorized_user.json")


def authenticate():
    import gspread

    if not os.path.exists(CLIENT_SECRET):
        print("\n" + "=" * 60)
        print("ERROR: OAuth client credentials not found!")
        print("=" * 60)
        print(f"\nExpected file: {CLIENT_SECRET}")
        print("\nQuick setup (one-time, ~3 minutes):")
        print("  1. Go to: https://console.cloud.google.com")
        print("  2. Create a project (or select existing)")
        print("  3. Enable: Google Sheets API + Google Drive API")
        print("     https://console.cloud.google.com/apis/library")
        print("  4. Go to: https://console.cloud.google.com/apis/credentials")
        print('  5. Click "Create Credentials" > "OAuth client ID"')
        print('     - App type: "Desktop app"')
        print('     - Click "Create", then "Download JSON"')
        print(f"  6. Save the downloaded file as:")
        print(f"     {CLIENT_SECRET}")
        print("  7. Run this script again\n")
        sys.exit(1)

    gc = gspread.oauth(
        credentials_filename=CLIENT_SECRET,
        authorized_user_filename=TOKEN_FILE,
    )
    return gc


def upload():
    gc = authenticate()

    logger.info("Opening spreadsheet...")
    spreadsheet = gc.open_by_key(SPREADSHEET_ID)
    logger.info(f"Opened: {spreadsheet.title}")

    # Read CSV
    csv_path = os.path.join(os.path.dirname(__file__), CSV_FILE)
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        all_rows = list(reader)

    headers = all_rows[0]
    data_rows = all_rows[1:]
    logger.info(f"Read {len(data_rows)} rows from {CSV_FILE}")

    # Upload to first sheet
    try:
        ws = spreadsheet.worksheet("Hotels Data")
    except Exception:
        ws = spreadsheet.sheet1
        ws.update_title("Hotels Data")

    ws.clear()
    ws.resize(rows=len(all_rows) + 1, cols=len(headers))

    # Upload in batches of 500 rows to avoid API limits
    batch_size = 500
    ws.update([headers], value_input_option="USER_ENTERED")
    for i in range(0, len(data_rows), batch_size):
        batch = data_rows[i:i + batch_size]
        start_row = i + 2  # row 1 is header
        cell = f"A{start_row}"
        ws.update(batch, cell, value_input_option="USER_ENTERED")
        logger.info(f"  Uploaded rows {i + 1}-{min(i + batch_size, len(data_rows))}")

    ws.format("1:1", {"textFormat": {"bold": True}})
    ws.freeze(rows=1)
    logger.info(f"Uploaded {len(data_rows)} rows to 'Hotels Data'")

    # Summary sheet
    _write_summary(spreadsheet, data_rows, headers)

    print(f"\nDone! View your data at:")
    print(f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}")


def _write_summary(spreadsheet, data_rows, headers):
    try:
        ws = spreadsheet.worksheet("Summary")
    except Exception:
        ws = spreadsheet.add_worksheet("Summary", rows=30, cols=3)

    ws.clear()

    cat_idx = headers.index("category") if "category" in headers else None
    stars_idx = headers.index("stars") if "stars" in headers else None
    phone_idx = headers.index("phone") if "phone" in headers else None
    website_idx = headers.index("website") if "website" in headers else None

    categories = {}
    star_counts = {}
    with_phone = 0
    with_website = 0

    for row in data_rows:
        if cat_idx is not None and cat_idx < len(row):
            cat = row[cat_idx] or "Unknown"
            categories[cat] = categories.get(cat, 0) + 1
        if stars_idx is not None and stars_idx < len(row) and row[stars_idx]:
            star_counts[row[stars_idx]] = star_counts.get(row[stars_idx], 0) + 1
        if phone_idx is not None and phone_idx < len(row) and row[phone_idx]:
            with_phone += 1
        if website_idx is not None and website_idx < len(row) and row[website_idx]:
            with_website += 1

    summary = [
        ["Metric", "Value"],
        ["Total Accommodations", len(data_rows)],
        ["With Phone Number", with_phone],
        ["With Website", with_website],
        [""],
        ["Category", "Count"],
    ]
    for cat, count in sorted(categories.items(), key=lambda x: -x[1]):
        summary.append([cat, count])

    if star_counts:
        summary.append([""])
        summary.append(["Star Rating", "Count"])
        for s, count in sorted(star_counts.items(), key=lambda x: str(x[0]), reverse=True):
            summary.append([f"{s} stars", count])

    summary.append([""])
    summary.append(["Data Source", "OpenStreetMap (Overpass API)"])

    ws.update(summary, value_input_option="USER_ENTERED")
    ws.format("1:1", {"textFormat": {"bold": True}})
    logger.info("Wrote Summary sheet")


if __name__ == "__main__":
    upload()
