"""
Retry failed tags and merge with existing raw_data.json.
Run this after the initial collection to fill in gaps from rate-limited tags.

Usage: python merge_and_retry.py
"""

import json
import subprocess
import time
import logging
import sys
from config import DA_NANG_BBOX
from collector import build_overpass_query, _query_overpass
from processor import raw_to_dataframe, deduplicate, clean

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Tags that were missed in the initial run
MISSING_TAGS = [
    '"tourism"="hotel"',
    '"tourism"="apartment"',
    '"tourism"="resort"',
]


def main():
    # Load existing data
    try:
        with open("raw_data.json", "r", encoding="utf-8") as f:
            existing = json.load(f)
        logger.info(f"Loaded {len(existing)} existing records")
    except FileNotFoundError:
        existing = []
        logger.info("No existing data found, starting fresh")

    existing_ids = {p["osm_id"] for p in existing}
    new_places = []

    for tag in MISSING_TAGS:
        logger.info(f"Retrying: {tag}")
        query = build_overpass_query(tag)
        try:
            data = _query_overpass(query)
            elements = data.get("elements", [])
            logger.info(f"  -> {len(elements)} elements")

            for el in elements:
                osm_id = el.get("id")
                if osm_id in existing_ids:
                    continue
                existing_ids.add(osm_id)

                tags = el.get("tags", {})
                if el["type"] == "node":
                    lat, lon = el.get("lat"), el.get("lon")
                else:
                    center = el.get("center", {})
                    lat, lon = center.get("lat"), center.get("lon")

                if not lat or not lon:
                    continue

                from collector import _build_address
                new_places.append({
                    "osm_id": osm_id,
                    "osm_type": el["type"],
                    "name": tags.get("name", tags.get("name:en", "")),
                    "name_vi": tags.get("name:vi", ""),
                    "address": _build_address(tags),
                    "phone": tags.get("phone", tags.get("contact:phone", "")),
                    "email": tags.get("email", tags.get("contact:email", "")),
                    "website": tags.get("website", tags.get("contact:website", "")),
                    "stars": tags.get("stars", ""),
                    "rooms": tags.get("rooms", ""),
                    "tourism_type": tags.get("tourism", ""),
                    "latitude": lat,
                    "longitude": lon,
                    "osm_url": f"https://www.openstreetmap.org/{el['type']}/{osm_id}",
                    "operator": tags.get("operator", ""),
                    "brand": tags.get("brand", ""),
                    "internet_access": tags.get("internet_access", ""),
                    "wheelchair": tags.get("wheelchair", ""),
                })
        except RuntimeError as e:
            logger.warning(f"  -> Still failing: {e}")

        time.sleep(10)

    if new_places:
        all_data = existing + new_places
        with open("raw_data.json", "w", encoding="utf-8") as f:
            json.dump(all_data, f, ensure_ascii=False, indent=2)
        logger.info(f"Merged: {len(existing)} existing + {len(new_places)} new = {len(all_data)} total")

        # Regenerate CSV
        df = raw_to_dataframe(all_data)
        df = deduplicate(df)
        df = clean(df)
        df.to_csv("danang_hotels.csv", index=False, encoding="utf-8-sig")
        logger.info(f"Updated CSV with {len(df)} records")
        print(f"\nCategories: {dict(df['category'].value_counts())}")
    else:
        logger.info("No new data collected. Try again later when API rate limits reset.")


if __name__ == "__main__":
    main()
