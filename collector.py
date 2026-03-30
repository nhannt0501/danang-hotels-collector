import json
import subprocess
import time
import logging
from config import DA_NANG_BBOX, ACCOMMODATION_TAGS

logger = logging.getLogger(__name__)

OVERPASS_URL = "https://overpass-api.de/api/interpreter"


def build_overpass_query(tag):
    """Build an Overpass QL query for a single accommodation type in Da Nang."""
    south, west, north, east = DA_NANG_BBOX
    bbox = f"{south},{west},{north},{east}"

    query = (
        "[out:json][timeout:120];\n"
        "(\n"
        f"  node[{tag}]({bbox});\n"
        f"  way[{tag}]({bbox});\n"
        f"  relation[{tag}]({bbox});\n"
        ");\n"
        "out center tags;\n"
    )
    return query


def build_full_query():
    """Build the combined query (used for dry-run display only)."""
    south, west, north, east = DA_NANG_BBOX
    bbox = f"{south},{west},{north},{east}"
    union_parts = []
    for tag in ACCOMMODATION_TAGS:
        union_parts.append(f"  node[{tag}]({bbox});")
        union_parts.append(f"  way[{tag}]({bbox});")
        union_parts.append(f"  relation[{tag}]({bbox});")
    return (
        "[out:json][timeout:120];\n(\n"
        + "\n".join(union_parts) + "\n);\nout center tags;\n"
    )


def _query_overpass(query):
    """Send query to Overpass API via curl (more reliable than requests on Windows)."""
    for attempt in range(3):
        try:
            logger.info(f"Querying Overpass API (attempt {attempt + 1})...")
            result = subprocess.run(
                ["curl", "-s", "--max-time", "120", "-d", f"data={query}", OVERPASS_URL],
                capture_output=True, timeout=150,
            )
            if result.returncode != 0:
                logger.warning(f"curl failed (exit {result.returncode})")
                time.sleep(15)
                continue
            data = json.loads(result.stdout.decode("utf-8"))
            return data
        except (subprocess.TimeoutExpired, json.JSONDecodeError, UnicodeDecodeError) as e:
            logger.warning(f"Attempt {attempt + 1} failed: {e}")
            time.sleep(15)
    raise RuntimeError("Overpass API query failed after 3 attempts")


def collect_all():
    """Query Overpass API per tag and return a list of accommodation dicts."""
    all_elements = []

    for i, tag in enumerate(ACCOMMODATION_TAGS):
        logger.info(f"Querying tag {i + 1}/{len(ACCOMMODATION_TAGS)}: {tag}")
        query = build_overpass_query(tag)
        try:
            data = _query_overpass(query)
            elements = data.get("elements", [])
            logger.info(f"  -> {len(elements)} elements")
            all_elements.extend(elements)
        except RuntimeError as e:
            logger.warning(f"  -> SKIPPED {tag}: {e}")
        time.sleep(5)  # be polite to the API

    logger.info(f"Total elements from all queries: {len(all_elements)}")

    places = []
    seen_ids = set()

    for el in all_elements:
        osm_id = el.get("id")
        if osm_id in seen_ids:
            continue
        seen_ids.add(osm_id)

        tags = el.get("tags", {})

        # Get coordinates (nodes have lat/lon directly, ways/relations use 'center')
        if el["type"] == "node":
            lat = el.get("lat")
            lon = el.get("lon")
        else:
            center = el.get("center", {})
            lat = center.get("lat")
            lon = center.get("lon")

        if not lat or not lon:
            continue

        places.append({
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

    logger.info(f"Collected {len(places)} unique accommodations")
    return places


def _build_address(tags):
    """Construct address from OSM addr:* tags."""
    parts = []
    for key in ["addr:housenumber", "addr:street", "addr:district", "addr:city", "addr:postcode"]:
        val = tags.get(key, "")
        if val:
            parts.append(val)
    return ", ".join(parts) if parts else tags.get("addr:full", "")
