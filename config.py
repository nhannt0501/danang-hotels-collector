import os
from dotenv import load_dotenv

load_dotenv()

SERVICE_ACCOUNT_FILE = os.path.join(os.path.dirname(__file__), "credentials", "service-account.json")
SPREADSHEET_NAME = "Da Nang Hotels & Accommodations"

# Da Nang bounding box (south, west, north, east)
DA_NANG_BBOX = (15.9750, 108.1500, 16.1150, 108.2800)

# Overpass API endpoint
OVERPASS_URL = "https://overpass-api.de/api/interpreter"

# OSM tags to query for accommodations
ACCOMMODATION_TAGS = [
    '"tourism"="hotel"',
    '"tourism"="hostel"',
    '"tourism"="guest_house"',
    '"tourism"="motel"',
    '"tourism"="resort"',
    '"tourism"="apartment"',
    '"tourism"="chalet"',
]
