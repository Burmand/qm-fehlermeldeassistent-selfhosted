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

# Speech to text often writes small numbers as words ("zwei Teile", "Linie drei")
NUMBER_WORDS = {
    "null": 0, "eins": 1, "eine": 1, "einem": 1, "einen": 1, "ein": 1,
    "zwei": 2, "drei": 3, "vier": 4, "fünf": 5, "sechs": 6, "sieben": 7,
    "acht": 8, "neun": 9, "zehn": 10, "elf": 11, "zwölf": 12,
}
# Longer words first, so "eins" is not read as "ein"
NUMBER = "(\\d+|" + "|".join(sorted(NUMBER_WORDS, key=len, reverse=True)) + ")"

# Same patterns as the Power Fx Match calls in v1, plus number words
CODE_PATTERN = re.compile(r"\b([kmus])\s*-?\s*(\d{3})\b", re.IGNORECASE)
STATION_PATTERN = re.compile(rf"station\s*s?\s*{NUMBER}\b", re.IGNORECASE)
LINE_PATTERN = re.compile(rf"\b(?:linie|line)\s*l?\s*{NUMBER}\b", re.IGNORECASE)
QUANTITY_PATTERN = re.compile(rf"\b{NUMBER}\s*(?:teil(?:e|en)?|stück|stk)\b", re.IGNORECASE)

# Synonyms for the defect types, from the agent design of v1.
# "Maß" only as a whole word, so "Maßnahme" does not count as Maßabweichung.
DEFECT_PATTERNS = {
    "Undichtigkeit": re.compile(r"undicht|nicht dicht|leck", re.IGNORECASE),
    "Kratzer": re.compile(r"kratz|riefe", re.IGNORECASE),
    "Maßabweichung": re.compile(
        r"\bma(?:ß|ss)(?:e|abweichung(?:en)?)?\b|zu gro(?:ß|ss)|zu klein|toleranz", re.IGNORECASE
    ),
    "Sonstiges": re.compile(r"\banderes\b|sonstig", re.IGNORECASE),
}


# Read a number that is written as digits or as a word
def to_number(text: str) -> int:
    return int(text) if text.isdigit() else NUMBER_WORDS[text.lower()]


# Find a code in free text and write it as letter, hyphen, number (k102 becomes K-102)
def find_code(text: str) -> str | None:
    match = CODE_PATTERN.search(text)
    if match is None:
        return None
    return f"{match.group(1).upper()}-{match.group(2)}"


# Check a code against the closed list before any search or model call
def is_known_code(code: str) -> bool:
    return code in KNOWN_CODES


# Find a station number in free text ("Station 32", "station S32", "Station drei")
def find_station(text: str) -> int | None:
    match = STATION_PATTERN.search(text)
    if match is None:
        return None
    return to_number(match.group(1))


# Find a line number in free text ("Linie 3", "Linie L3", "Linie drei")
def find_line(text: str) -> int | None:
    match = LINE_PATTERN.search(text)
    if match is None:
        return None
    return to_number(match.group(1))


# Find the number of parts ("2 Teile", "zwei Teile", "ein Teil", "5 Stück")
def find_quantity(text: str) -> int | None:
    match = QUANTITY_PATTERN.search(text)
    if match is None:
        return None
    return to_number(match.group(1))


# Find the defect type by its synonyms ("undicht" is Undichtigkeit, "zu groß" is Maßabweichung)
def find_defect_type(text: str) -> str | None:
    for defect_type, pattern in DEFECT_PATTERNS.items():
        if pattern.search(text):
            return defect_type
    return None


# Every station belongs to exactly one line, so the line follows from the station
def line_of_station(station: int) -> int | None:
    for line, stations in LINE_STATIONS.items():
        if station in stations:
            return line
    return None


# A station exists if it is on one of the four lines
def station_exists(station: int) -> bool:
    return any(station in stations for stations in LINE_STATIONS.values())


# A report is only valid if the station belongs to the chosen line
def station_on_line(line: int, station: int) -> bool:
    return station in LINE_STATIONS.get(line, [])


# Station ID in the same form as in the Power BI report of v1 (L3_S32)
def station_id(line: int, station: int) -> str:
    return f"L{line}_S{station}"
