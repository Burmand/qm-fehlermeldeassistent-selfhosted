# Split a spoken or typed report into the fields of the form, with the fixed rules of v1.
# No model is used here: the rules are fast, and the worker checks the fields before saving.
from rules import find_defect_type, find_line, find_quantity, find_station, line_of_station
from schemas import ReportDraft

UNKNOWN_LINE = "Linie {line} kenne ich nicht. Im Werk gibt es die Linien 0, 1, 2 und 3."


def parse_report(text: str) -> ReportDraft:
    hints: list[str] = []

    line = find_line(text)
    if line is not None and line not in (0, 1, 2, 3):
        hints.append(UNKNOWN_LINE.format(line=line))
        line = None

    # Without a line, the station tells which line it is
    station = find_station(text)
    if line is None and station is not None:
        line = line_of_station(station)

    # Same range as in the form: 1 to 1000 parts
    quantity = find_quantity(text)
    if quantity is not None and not 1 <= quantity <= 1000:
        quantity = None

    draft = ReportDraft(
        line=line,
        station=station,
        defect_type=find_defect_type(text),
        quantity=quantity,
        description=text.strip(),
        hints=hints,
    )
    draft.missing = [field for field in ("line", "station", "defect_type", "quantity") if getattr(draft, field) is None]
    return draft
