# Answer a question about a defect code from the catalogue ("Fehlercode erklären" in v1)
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

import config
import llm
from catalogue import listed_stations
from models import CatalogueChunk
from rules import find_code, find_station, is_known_code, station_exists
from schemas import ExplainResponse, Source

# Fixed messages, same wording as in v1
NO_CODE = (
    "Das sieht nicht nach einem Fehlercode aus. "
    "Die Codes im Katalog haben die Form K-101, M-204 oder U-301."
)
UNKNOWN_CODE = (
    "Den Code {code} gibt es im Fehlerkatalog nicht. Bitte prüf den Code noch einmal. "
    "Wenn er stimmt, gib den Fehler bitte direkt an die Qualitätssicherung."
)
NOT_FOUND = (
    "Zu {code} finde ich im Fehlerkatalog gerade keine Angaben. "
    "Bitte frag bei der Qualitätssicherung nach."
)
NO_STATION = (
    "Kurzer Hinweis, Station {station} gibt es im Werk nicht. "
    "Bitte prüf die Nummer am Stationsschild."
)
OTHER_STATION = (
    "{code} steht im Katalog nur für {listed}, nicht für Station S{station}. "
    "Bitte prüf den Code."
)

# Rules for the model, based on the additional instructions of v1
SYSTEM_PROMPT = (
    "Du bist der QM-Fehlermeldeassistent in einem Werk. "
    "Beantworte die Frage nur mit den Auszügen aus dem Fehlerkatalog, die du bekommst. "
    "Nenne zum Code die Bezeichnung, die Stationen, die typischen Ursachen, "
    "die erste Maßnahme und die Eskalation. "
    "Erfinde keine Codes, Ursachen oder Maßnahmen und nutze kein Wissen außerhalb der Auszüge. "
    "Wenn die Auszüge die Frage nicht beantworten, sag das. "
    "Antworte auf Deutsch, kurz und per du."
)

# How many catalogue chunks the model gets at most
TOP_K = 3


# Find the closest chunks: the entry of this code and the general part of the catalogue
def search(session: Session, code: str, query_vector: list[float]) -> list[tuple[CatalogueChunk, float]]:
    distance = CatalogueChunk.embedding.cosine_distance(query_vector)
    rows = session.execute(
        select(CatalogueChunk, distance)
        .where(CatalogueChunk.embed_model == config.EMBED_MODEL)
        # Never the entry of another code, so the model cannot mix up two codes
        .where(or_(CatalogueChunk.code == code, CatalogueChunk.code.is_(None)))
        .order_by(distance)
        .limit(TOP_K)
    ).all()

    # Cosine similarity is 1 minus the cosine distance. Weak matches are dropped.
    results = [(chunk, 1 - float(dist)) for chunk, dist in rows]
    return [(chunk, similarity) for chunk, similarity in results if similarity >= config.MIN_SIMILARITY]


# Put the found passages and the question into one prompt.
# The list of fields comes last, because small models follow the last instruction best.
def build_prompt(question: str, code: str, found: list[tuple[CatalogueChunk, float]]) -> str:
    passages = "\n\n".join(f"[Seite {chunk.page}]\n{chunk.text}" for chunk, _ in found)
    return (
        f"Auszüge aus dem Fehlerkatalog:\n\n{passages}\n\n"
        f"Frage: {question}\n\n"
        f"Nenne zu {code} die Bezeichnung, die Stationen, die typischen Ursachen, "
        "die erste Maßnahme und die Eskalation, so wie sie in den Auszügen stehen."
    )


# The whole flow: code check, station check, search, answer
def explain(question: str, session: Session) -> ExplainResponse:
    # 1. Read the code. Without a code there is nothing to look up.
    code = find_code(question)
    if code is None:
        return ExplainResponse(status="no_code", answer=NO_CODE)

    # 2. A station that does not exist gets a hint and is then ignored
    hints: list[str] = []
    station = find_station(question)
    if station is not None and not station_exists(station):
        hints.append(NO_STATION.format(station=station))
        station = None

    # 3. Check the code against the closed list. Unknown codes never reach the search or the model.
    if not is_known_code(code):
        return ExplainResponse(
            status="unknown_code", code=code, answer=UNKNOWN_CODE.format(code=code), hints=hints
        )

    # 4. Search the catalogue with the same kind of text v1 sent to Copilot Studio
    query = f"Fehlercode {code}"
    if station is not None:
        query += f", gemeldet an Station S{station}"
    found = search(session, code, llm.embed([query + f". Frage: {question}"])[0])

    # 5. If the entry of the code was not found, say so instead of asking the model
    entry = next((chunk for chunk, _ in found if chunk.code == code), None)
    if entry is None:
        return ExplainResponse(
            status="not_found", code=code, answer=NOT_FOUND.format(code=code), hints=hints
        )

    # 6. A real station that is not listed for this code gets a hint (v1 left this to the model)
    listed = listed_stations(entry.text)
    if station is not None and station not in listed:
        listed_text = ", ".join(f"S{number}" for number in listed)
        hints.append(OTHER_STATION.format(code=code, listed=listed_text, station=station))

    # 7. The model writes the answer from the found passages only.
    # A station problem is already covered by the fixed hint, so the model only gets
    # a question about the code. Otherwise small models repeat the wrong station.
    if hints:
        question = f"Was bedeutet Fehlercode {code} und was ist zu tun?"
    answer = llm.chat(SYSTEM_PROMPT, build_prompt(question, code, found))

    return ExplainResponse(
        status="answered",
        code=code,
        answer=answer,
        hints=hints,
        sources=[
            Source(title=chunk.title, page=chunk.page, text=chunk.text, similarity=round(similarity, 3))
            for chunk, similarity in found
        ],
        model=config.chat_model_name(),
    )
