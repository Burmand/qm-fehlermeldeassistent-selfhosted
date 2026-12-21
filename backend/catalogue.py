# Read the defect catalogue PDF and split it into chunks for the vector search
import re
from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader

CATALOGUE_PATH = Path(__file__).parent / "knowledge" / "Fehlerkatalog.pdf"

# A code entry starts with a line like "M-204 Durchmesser außerhalb der Toleranz"
ENTRY_START = re.compile(r"^([KMUS]-\d{3}) (.+)$")

# Headings in the general part before the codes
SECTION_HEADINGS = ("Aufbau der Codes", "Allgemeine Regel")

# Field names inside a code entry. In the PDF each name is on its own line.
FIELD_NAMES = ("Stationen", "Typische Ursachen", "Erste Maßnahme", "Eskalation")


# One searchable piece of the catalogue
@dataclass
class Chunk:
    title: str
    page: int
    code: str | None = None  # None for the general part
    lines: list[str] = field(default_factory=list)

    # Text that gets embedded and shown as the source
    @property
    def text(self) -> str:
        if self.code is None:
            # PDF lines break in the middle of sentences, so join them with spaces
            return self.title + "\n" + " ".join(self.lines)
        # Every line gets a field name. Without "Bezeichnung:" the small model did not see
        # that the words after the code are its name and mostly left them out (see eval/).
        name = self.title.removeprefix(self.code).strip()
        return "\n".join([f"Code: {self.code}", f"Bezeichnung: {name}", *join_fields(self.lines)])


# Turn "Stationen L0 S0, L0 S1" into "Stationen: L0 S0, L0 S1"
# (some PDF readers put the field name on its own line, so both layouts are handled)
def join_fields(lines: list[str]) -> list[str]:
    fields: list[str] = []
    for line in lines:
        name = next((n for n in FIELD_NAMES if line == n or line.startswith(n + " ")), None)
        if name is not None:
            fields.append(f"{name}: {line[len(name):].strip()}".rstrip())
        elif fields:
            # A value can wrap onto the next line, so keep adding to the last field
            fields[-1] += " " + line
    return fields


# Split the PDF into the general part (title, code structure, general rule) and one chunk per code
def read_chunks(path: Path = CATALOGUE_PATH) -> list[Chunk]:
    chunks: list[Chunk] = []
    current: Chunk | None = None

    for page_number, page in enumerate(PdfReader(path).pages, start=1):
        for raw_line in page.extract_text().splitlines():
            line = raw_line.strip()
            if not line:
                continue

            entry = ENTRY_START.match(line)
            if entry:
                current = Chunk(title=line, page=page_number, code=entry.group(1))
                chunks.append(current)
            elif line in SECTION_HEADINGS or not chunks:
                # A new section, or the title line at the very top
                current = Chunk(title=line, page=page_number)
                chunks.append(current)
            elif line == "Fehlercodes":
                # Only a heading before the list of codes
                current = None
            elif current is not None:
                current.lines.append(line)

    return chunks


# Station numbers listed for a code, read from "Stationen: L3 S32, L3 S33"
def listed_stations(chunk_text: str) -> list[int]:
    for line in chunk_text.splitlines():
        if line.startswith("Stationen:"):
            return [int(number) for number in re.findall(r"S(\d+)", line)]
    return []
