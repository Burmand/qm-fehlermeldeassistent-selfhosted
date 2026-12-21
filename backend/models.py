# Define how application data is stored in PostgreSQL tables
import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


# A defect report from the shop floor (in v1 this was a row in Excel)
class Report(Base):
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    line: Mapped[int]
    station: Mapped[int]
    station_id: Mapped[str] = mapped_column(String(10))
    defect_type: Mapped[str] = mapped_column(String(30))
    quantity: Mapped[int]
    description: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# A piece of the defect catalogue with its embedding
class CatalogueChunk(Base):
    __tablename__ = "catalogue_chunks"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str | None] = mapped_column(String(10))  # None for the general part
    title: Mapped[str] = mapped_column(String(200))
    text: Mapped[str] = mapped_column(Text)
    page: Mapped[int]
    # The model that made the vector. A new model means the catalogue is embedded again.
    embed_model: Mapped[str] = mapped_column(String(100))
    # No fixed size, so the embedding model can be changed in .env without a migration
    embedding: Mapped[list[float]] = mapped_column(Vector())
