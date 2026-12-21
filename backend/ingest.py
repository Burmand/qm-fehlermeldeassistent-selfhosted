# Load the catalogue into pgvector. Runs at container start and skips work that is already done.
import sys

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

import config
import llm
from catalogue import read_chunks
from database import engine
from models import CatalogueChunk


def main(force: bool = False) -> None:
    with Session(engine) as session:
        # Already embedded with the current model? Then there is nothing to do.
        existing = session.scalar(
            select(func.count())
            .select_from(CatalogueChunk)
            .where(CatalogueChunk.embed_model == config.EMBED_MODEL)
        )
        if existing and not force:
            print(f"Catalogue already loaded ({existing} chunks, {config.EMBED_MODEL})")
            return

        # Remove old chunks, for example from another embedding model
        session.execute(delete(CatalogueChunk))

        chunks = read_chunks()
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
    # "python ingest.py --force" loads the catalogue again, for example after the PDF changed
    main(force="--force" in sys.argv)
