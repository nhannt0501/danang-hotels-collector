"""
Da Nang Hotels & Accommodations Collector (OpenStreetMap)

Collects accommodation data from OpenStreetMap via Overpass API
and exports to Google Sheets.

Usage:
    python main.py                  # Full run: collect + export to Sheets
    python main.py --output-csv     # Also save local CSV backup
    python main.py --csv-only       # Save CSV only (no Google Sheets)
    python main.py --dry-run        # Show query without calling API
"""

import argparse
import json
import logging
import sys

from collector import collect_all, build_full_query
from processor import raw_to_dataframe, deduplicate, clean
from exporter import export_to_sheets

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="Collect Da Nang accommodation data from OSM")
    parser.add_argument("--output-csv", action="store_true", help="Save a local CSV backup")
    parser.add_argument("--csv-only", action="store_true", help="Save CSV only, skip Google Sheets")
    parser.add_argument("--dry-run", action="store_true", help="Show Overpass query without running")
    args = parser.parse_args()

    if args.dry_run:
        print("\nOverpass query that would be sent:\n")
        print(build_full_query())
        return

    # Step 1: Collect from OSM
    logger.info("=== Collecting data from OpenStreetMap ===")
    places = collect_all()

    if not places:
        logger.warning("No results found. Check your bounding box or try again later.")
        sys.exit(1)

    # Save raw backup
    with open("raw_data.json", "w", encoding="utf-8") as f:
        json.dump(places, f, ensure_ascii=False, indent=2)
    logger.info("Saved raw data to raw_data.json")

    # Step 2: Process
    logger.info("=== Processing data ===")
    df = raw_to_dataframe(places)
    df = deduplicate(df)
    df = clean(df)

    # Step 3: Export
    if args.output_csv or args.csv_only:
        csv_path = "danang_hotels.csv"
        df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        logger.info(f"Saved CSV to {csv_path}")

    if not args.csv_only:
        logger.info("=== Exporting to Google Sheets ===")
        url = export_to_sheets(df)
    else:
        url = "(CSV only)"

    # Summary
    print(f"\n{'=' * 50}")
    print(f"Collection complete!")
    print(f"  Total accommodations: {len(df)}")
    print(f"  Categories: {dict(df['category'].value_counts())}")
    if url != "(CSV only)":
        print(f"  Spreadsheet: {url}")
    print(f"{'=' * 50}")


if __name__ == "__main__":
    main()
