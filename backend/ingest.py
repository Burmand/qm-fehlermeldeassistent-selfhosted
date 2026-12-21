# Load the catalogue into pgvector. Runs at container start and skips work that is already done.
import sys

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

import config
import llm
from catalogue import read_chunks
from database import engine
from models import CatalogueChunk


def main(force: bool = False) -> None:
    chunks = read_chunks()

    with Session(engine) as session:
        # Same passages, embedded with the current model? Then there is nothing to do.
        # A new PDF, a change in catalogue.py or another embedding model all load it again.
        stored = session.scalars(
            select(CatalogueChunk.text).where(CatalogueChunk.embed_model == config.EMBED_MODEL)
        ).all()
        if sorted(stored) == sorted(chunk.text for chunk in chunks) and not force:
            print(f"Catalogue already loaded ({len(stored)} chunks, {config.EMBED_MODEL})")
            return

        # Remove old chunks, for example from another embedding model
        session.execute(delete(CatalogueChunk))

        vectors = llm.embed([chunk.text for chunk in chunks])

        session.add_all(
            CatalogueChunk(
                code=chunk.code,
                title=chunk.title,
                text=chunk.text,
                page=chunk.page,
                embed_model=config.EMBED_MODEL,
                embedding=vector,
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        )
        session.commit()
        print(f"Loaded {len(chunks)} chunks with {config.EMBED_MODEL}")


if __name__ == "__main__":
    # "python ingest.py --force" loads the catalogue again even if nothing changed
    main(force="--force" in sys.argv)
