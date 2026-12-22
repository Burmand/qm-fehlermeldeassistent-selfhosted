# Define and validate the data the API receives and returns
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

DefectType = Literal["Kratzer", "Maßabweichung", "Undichtigkeit", "Sonstiges"]


# A defect report as the client sends it. The station check is in main.py.
class ReportCreate(BaseModel):
    line: int = Field(ge=0, le=3)
    station: int = Field(ge=0)
    defect_type: DefectType
    quantity: int = Field(ge=1, le=1000)
    description: str = Field(min_length=3, max_length=2000)


# The lines of the plant with their stations, and the known defect codes
class PlantLine(BaseModel):
    line: int
    stations: list[int]


class PlantResponse(BaseModel):
    lines: list[PlantLine]
    codes: list[str]


# Result of the check before the worker confirms
class ReportCheck(BaseModel):
    station_id: str
    summary: str


# A saved report as the API returns it
class ReportResponse(ReportCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    station_id: str
    created_at: datetime


# The text of a spoken or typed report, before it is split into fields
class ReportText(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


# The fields read from the text. Empty fields still have to be filled in on the page.
class ReportDraft(BaseModel):
    line: int | None = None
    station: int | None = None
    defect_type: DefectType | None = None
    quantity: int | None = None
    description: str
    missing: list[str] = []
    hints: list[str] = []


# What the speech service understood
class Transcript(BaseModel):
    text: str


# A question about a defect code
class ExplainRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


# A catalogue passage the answer is based on
class Source(BaseModel):
    title: str
    page: int
    text: str
    similarity: float


# The answer to a code question
class ExplainResponse(BaseModel):
    # answered: model answer from the catalogue
    # no_code, unknown_code, not_found: fixed message, the model was not asked
    status: Literal["answered", "no_code", "unknown_code", "not_found"]
    code: str | None = None
    answer: str
    hints: list[str] = []
    sources: list[Source] = []
    model: str | None = None
