import logging
import gspread
import pandas as pd
from config import SERVICE_ACCOUNT_FILE, SPREADSHEET_NAME

logger = logging.getLogger(__name__)

EXPORT_COLUMNS = [
    "name", "name_vi", "category", "stars", "address", "phone", "email",
    "website", "rooms", "operator", "brand", "internet_access", "wheelchair",
    "latitude", "longitude", "osm_url", "collected_at",
]


def authenticate():
    return gspread.service_account(filename=SERVICE_ACCOUNT_FILE)


def export_to_sheets(df):
    """Export DataFrame to Google Sheets with data + summary sheets."""
    gc = authenticate()

    try:
        spreadsheet = gc.open(SPREADSHEET_NAME)
        logger.info(f"Opened existing spreadsheet: {SPREADSHEET_NAME}")
    except gspread.SpreadsheetNotFound:
        spreadsheet = gc.create(SPREADSHEET_NAME)
        logger.info(f"Created new spreadsheet: {SPREADSHEET_NAME}")

    # --- Hotels Data sheet ---
    try:
        ws_data = spreadsheet.worksheet("Hotels Data")
    except gspread.WorksheetNotFound:
        ws_data = spreadsheet.add_worksheet("Hotels Data", rows=1000, cols=20)

    export_df = df[[c for c in EXPORT_COLUMNS if c in df.columns]].fillna("")
    headers = export_df.columns.tolist()
    values = export_df.astype(str).values.tolist()

    ws_data.clear()
    ws_data.update([headers] + values, value_input_option="USER_ENTERED")
    ws_data.format("1:1", {"textFormat": {"bold": True}})
    ws_data.freeze(rows=1)
    logger.info(f"Wrote {len(values)} rows to 'Hotels Data'")

    # --- Summary sheet ---
    try:
        ws_summary = spreadsheet.worksheet("Summary")
    except gspread.WorksheetNotFound:
        ws_summary = spreadsheet.add_worksheet("Summary", rows=30, cols=5)

    summary = _build_summary(df)
    ws_summary.clear()
    ws_summary.update(summary, value_input_option="USER_ENTERED")
    ws_summary.format("1:1", {"textFormat": {"bold": True}})
    logger.info("Wrote summary sheet")

    # Remove default Sheet1
    try:
        spreadsheet.del_worksheet(spreadsheet.worksheet("Sheet1"))
    except Exception:
        pass

    url = spreadsheet.url
    logger.info(f"Spreadsheet URL: {url}")
    return url


def _build_summary(df):
    total = len(df)
    with_phone = int(df["phone"].ne("").sum())
    with_website = int(df["website"].ne("").sum())
    with_stars = int(df["stars_num"].notna().sum()) if "stars_num" in df.columns else 0

    rows = [
        ["Metric", "Value"],
        ["Total Accommodations", total],
        ["With Phone Number", with_phone],
        ["With Website", with_website],
        ["With Star Rating", with_stars],
        [""],
        ["Category", "Count"],
    ]
    for cat, count in df["category"].value_counts().items():
        rows.append([cat, int(count)])

    if with_stars > 0:
        rows.append([""])
        rows.append(["Star Rating", "Count"])
        for stars, count in df["stars_num"].dropna().value_counts().sort_index(ascending=False).items():
            rows.append([f"{int(stars)} stars", int(count)])

    rows.append([""])
    rows.append(["Data Source", "OpenStreetMap (Overpass API)"])
    rows.append(["Collection Date", df["collected_at"].iloc[0] if len(df) > 0 else ""])

    return rows
