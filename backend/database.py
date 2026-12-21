# Configure the database connection and provide database sessions
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session

from config import DATABASE_URL

# Create SQLAlchemy's connection manager
engine = create_engine(DATABASE_URL)


# Classes inheriting from Base are database models
class Base(DeclarativeBase):
    pass


# Provide a temporary database session
def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
