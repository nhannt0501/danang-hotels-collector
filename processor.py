import logging
import pandas as pd
from datetime import datetime

logger = logging.getLogger(__name__)

CATEGORY_MAP = {
    "hotel": "Hotel",
    "resort": "Resort",
    "guest_house": "Guest House",
    "hostel": "Hostel",
    "motel": "Motel",
    "apartment": "Apartment",
    "chalet": "Chalet",
}


def raw_to_dataframe(places):
    """Convert list of place dicts to DataFrame."""
    df = pd.DataFrame(places)
    df["collected_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    return df


def deduplicate(df):
    before = len(df)
    df = df.drop_duplicates(subset="osm_id", keep="first")
    removed = before - len(df)
    if removed:
        logger.info(f"Removed {removed} duplicates")
    return df


def clean(df):
    """Clean and enrich the DataFrame."""
    # Drop entries with no name
    df = df[df["name"].str.strip().ne("")].copy()

    # Fill missing values
    str_cols = ["phone", "email", "website", "address", "name_vi", "operator", "brand"]
    for col in str_cols:
        df[col] = df[col].fillna("").str.strip()

    # Map category
    df["category"] = df["tourism_type"].map(CATEGORY_MAP).fillna("Other")

    # Parse stars as numeric
    df["stars_num"] = pd.to_numeric(df["stars"], errors="coerce")

    # Sort: starred first (descending), then by name
    df = df.sort_values(
        ["stars_num", "name"], ascending=[False, True]
    ).reset_index(drop=True)

    logger.info(f"Processed {len(df)} places after cleaning")
    return df
