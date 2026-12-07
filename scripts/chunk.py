"""Split each policy into chunks, using 3 different strategies.

Reads:
  data/processed/pages.jsonl                    (made by extract.py)
Writes:
  data/processed/chunks_fixed.jsonl             strategy 1: fixed-size
  data/processed/chunks_recursive.jsonl         strategy 2: recursive
  data/processed/chunks_heading.jsonl           strategy 3: heading-aware
"""
import json
import re
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter

PAGES_FILE = Path("data/processed/pages.jsonl")
OUT_DIR = Path("data/processed")

CHUNK_SIZE = 1000     # maximum characters per chunk
OVERLAP = 150         # characters shared between neighbouring chunks
MIN_CHARS = 50        # chunks shorter than this are dropped

NUMBERED_HEADING = re.compile(r"(\d{1,2})\.\s+([A-Z].{0,80})")
APPENDIX_HEADING = re.compile(r"Appendix \d+:.{0,80}")


# ---------------------------------------------------------------------------
# Step 1: rebuild each document from its pages, remembering where pages start
# ---------------------------------------------------------------------------
def load_documents() -> list[dict]:
    """Group pages by document and join each document's pages into one text."""
    docs: dict[str, dict] = {}
    with PAGES_FILE.open(encoding="utf-8") as f:
        for line in f:
            page = json.loads(line)
            doc = docs.setdefault(page["doc_id"], {
                "doc_id": page["doc_id"],
                "title": page["title"],
                "domain": page["domain"],
                "text": "",
                "page_starts": [],   # list of (character position, page number)
            })
            if doc["text"]:
                doc["text"] += "\n\n"
            doc["page_starts"].append((len(doc["text"]), page["page"]))
            doc["text"] += page["text"]
    return list(docs.values())


def page_at(doc: dict, position: int) -> int:
    """Return the page number that contains a given character position."""
    page = doc["page_starts"][0][1]
    for start, page_num in doc["page_starts"]:
        if start <= position:
            page = page_num
        else:
            break
    return page


def make_chunk(doc: dict, strategy: str, number: int, start: int, text: str,
               section: str | None = None) -> dict:
    """Package one chunk with its labels."""
    return {
        "chunk_id": f"{doc['doc_id']}:{strategy}:{number}",
        "strategy": strategy,
        "doc_id": doc["doc_id"],
        "title": doc["title"],
        "domain": doc["domain"],
        "section": section,
        "page_start": page_at(doc, start),
        "page_end": page_at(doc, start + len(text) - 1),
        "text": text.strip(),
    }


# ---------------------------------------------------------------------------
# Strategy 1: fixed-size. Cut every CHUNK_SIZE characters, ignoring structure.
# ---------------------------------------------------------------------------
def chunk_fixed(doc: dict) -> list[dict]:
    chunks = []
    step = CHUNK_SIZE - OVERLAP
    for start in range(0, len(doc["text"]), step):
        text = doc["text"][start:start + CHUNK_SIZE]
        chunks.append(make_chunk(doc, "fixed", len(chunks), start, text))
    return chunks


# ---------------------------------------------------------------------------
# Strategy 2: recursive. Prefer to cut at paragraph breaks, then line breaks,
# then sentence ends, then spaces.
# ---------------------------------------------------------------------------
SPLITTER = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=OVERLAP,
    separators=["\n\n", "\n", ". ", " "],
    add_start_index=True,
)


def chunk_recursive(doc: dict) -> list[dict]:
    chunks = []
    for piece in SPLITTER.create_documents([doc["text"]]):
        start = piece.metadata["start_index"]
        chunks.append(make_chunk(doc, "recursive", len(chunks), start, piece.page_content))
    return chunks


# ---------------------------------------------------------------------------
# Strategy 3: heading-aware. Cut at section headings first, so a chunk never
# mixes two sections. Long sections are then split with the recursive splitter.
# ---------------------------------------------------------------------------
def find_headings(text: str) -> list[tuple[int, str]]:
    """Return (character position, heading text) for every real heading.

    A numbered line counts only if its number is exactly one more than the
    previous heading's number. This skips lists that restart at "1.".
    """
    headings = []
    expected = 1
    position = 0
    for line in text.split("\n"):
        stripped = line.strip()
        match = NUMBERED_HEADING.fullmatch(stripped)
        if match and int(match.group(1)) == expected:
            headings.append((position, stripped))
            expected += 1
        elif APPENDIX_HEADING.fullmatch(stripped):
            headings.append((position, stripped))
        position += len(line) + 1   # +1 for the "\n" removed by split
    return headings


def chunk_heading(doc: dict) -> list[dict]:
    text = doc["text"]
    headings = find_headings(text)

    # Section boundaries: start of document, every heading, end of document
    starts = [0] + [pos for pos, _ in headings]
    names = ["Document details"] + [name for _, name in headings]
    ends = starts[1:] + [len(text)]

    chunks = []
    for start, end, name in zip(starts, ends, names):
        section_text = text[start:end]
        if len(section_text) <= CHUNK_SIZE:
            chunks.append(make_chunk(doc, "heading", len(chunks), start, section_text, name))
            continue
        for piece in SPLITTER.create_documents([section_text]):
            piece_start = start + piece.metadata["start_index"]
            chunks.append(make_chunk(doc, "heading", len(chunks), piece_start,
                                     piece.page_content, name))
    return chunks


# ---------------------------------------------------------------------------
# Run all three strategies and save the results
# ---------------------------------------------------------------------------
STRATEGIES = {
    "fixed": chunk_fixed,
    "recursive": chunk_recursive,
    "heading": chunk_heading,
}


def main() -> None:
    docs = load_documents()
    for name, chunk_fn in STRATEGIES.items():
        all_chunks = []
        for doc in docs:
            all_chunks += [c for c in chunk_fn(doc) if len(c["text"]) >= MIN_CHARS]

        out_file = OUT_DIR / f"chunks_{name}.jsonl"
        with out_file.open("w", encoding="utf-8") as f:
            for chunk in all_chunks:
                f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

        avg = sum(len(c["text"]) for c in all_chunks) // len(all_chunks)
        print(f"{name:10s} {len(all_chunks):4d} chunks, average {avg} characters")

    # Show the headings found in each document, so you can check them by eye
    print("\nHeadings found (heading-aware strategy):")
    for doc in docs:
        print(f"\n{doc['doc_id']}")
        for pos, heading in find_headings(doc["text"]):
            print(f"  p{page_at(doc, pos):<3d} {heading}")


if __name__ == "__main__":
    main()