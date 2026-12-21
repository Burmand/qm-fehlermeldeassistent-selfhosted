# Fixed rules taken from the Copilot Studio version: known codes, lines and stations
import re

# The 11 codes in knowledge/Fehlerkatalog.pdf, the same closed list as in v1
KNOWN_CODES = (
    "K-101", "K-102", "K-103", "K-104",
    "M-201", "M-202", "M-203", "M-204", "M-205", "M-206",
    "U-301",
)

# Stations per line, as in the Bosch Kaggle data. S42 and S46 do not exist.
LINE_STATIONS = {
    0: list(range(24)),
    1: [24, 25],
    2: [26, 27, 28],
    3: [s for s in range(29, 52) if s not in (42, 46)],
}

# Short text per line for error messages
LINE_TEXT = {
    0: "S0 bis S23",
    1: "S24 und S25",
    2: "S26 bis S28",
    3: "S29 bis S51 ohne S42 und S46",
}

DEFECT_TYPES = ("Kratzer", "Maßabweichung", "Undichtigkeit", "Sonstiges")

# Same patterns as the Power Fx Match calls in v1
CODE_PATTERN = re.compile(r"\b([kmus])\s*-?\s*(\d{3})\b", re.IGNORECASE)
STATION_PATTERN = re.compile(r"station\s*s?\s*(\d+)", re.IGNORECASE)


# Find a code in free text and write it as letter, hyphen, number (k102 becomes K-102)
def find_code(text: str) -> str | None:
    match = CODE_PATTERN.search(text)
    if match is None:
        return None
    return f"{match.group(1).upper()}-{match.group(2)}"


# Check a code against the closed list before any search or model call
def is_known_code(code: str) -> bool:
    return code in KNOWN_CODES


# Find a station number in free text ("Station 32", "station S32")
def find_station(text: str) -> int | None:
    match = STATION_PATTERN.search(text)
    if match is None:
        return None
    return int(match.group(1))


# A station exists if it is on one of the four lines
def station_exists(station: int) -> bool:
    return any(station in stations for stations in LINE_STATIONS.values())


# A report is only valid if the station belongs to the chosen line
def station_on_line(line: int, station: int) -> bool:
    return station in LINE_STATIONS.get(line, [])


# Station ID in the same form as in the Power BI report of v1 (L3_S32)
def station_id(line: int, station: int) -> str:
    return f"L{line}_S{station}"
