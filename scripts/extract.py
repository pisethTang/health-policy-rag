"""Extract text from each PDF in data/raw/, page by page.

Writes:
  data/processed/pages.jsonl      one JSON record per page (used by later steps)
  data/processed/text/<doc>.txt   the same text, readable by a human
"""
import csv
import json
import re
from pathlib import Path

from pypdf import PdfReader

SOURCES = Path("data/sources.csv")
RAW_DIR = Path("data/raw")
OUT_DIR = Path("data/processed")
# NOISE = re.compile(r"(O?OFFICIAL\s*)+")
# A line is removed if the WHOLE line matches one of these
DROP_IF_WHOLE_LINE = [
    re.compile(r"(O?OFFICIAL\s*)+"),               # "OFFICIAL", "OOFFICIAL ... OFFICIAL"
    re.compile(r"For Official Use Only-I\d-A\d"),  # 2012 footer
]

# A line is removed if it CONTAINS one of these anywhere
DROP_IF_CONTAINS = [
    re.compile(r"\bPage \d+ of \d+\b"),  # page headers and footers
    re.compile(r"\.{5,}\s*\d+$"),        # contents lines: dots then a page number
]


# def clean(text: str) -> str:
#     """Strip noise lines and collapse runs of blank lines."""
#     lines = [line.rstrip() for line in text.splitlines()]
#     lines = [line for line in lines if not NOISE.fullmatch(line.strip())]
#     cleaned = "\n".join(lines)
#     return re.sub(r"\n\s*\n+", "\n\n", cleaned).strip()

def is_noise(line: str) -> bool:
    """True if the line is a header, footer, label or contents line."""
    s = line.strip()
    if any(p.fullmatch(s) for p in DROP_IF_WHOLE_LINE):
        return True
    return any(p.search(s) for p in DROP_IF_CONTAINS)


def clean(text: str) -> str:
    """Strip noise lines and collapse runs of blank lines."""
    lines = [line.rstrip() for line in text.splitlines()]
    lines = [line for line in lines if not is_noise(line)]
    cleaned = "\n".join(lines)
    return re.sub(r"\n\s*\n+", "\n\n", cleaned).strip()


def main() -> None:
    (OUT_DIR / "text").mkdir(parents=True, exist_ok=True)

    with SOURCES.open(newline="", encoding="utf-8") as f:
        docs = list(csv.DictReader(f))

    total_pages = 0
    with (OUT_DIR / "pages.jsonl").open("w", encoding="utf-8") as jsonl:
        for doc in docs:
            reader = PdfReader(RAW_DIR / f"{doc['doc_id']}.pdf")
            readable = []

            for page_num, page in enumerate(reader.pages, start=1):
                text = clean(page.extract_text() or "")
                if not text:
                    continue
                record = {
                    "doc_id": doc["doc_id"],
                    "title": doc["title"],
                    "domain": doc["domain"],
                    "page": page_num,
                    "text": text,
                }
                jsonl.write(json.dumps(record, ensure_ascii=False) + "\n")
                readable.append(f"--- page {page_num} ---\n{text}")
                total_pages += 1

            txt_path = OUT_DIR / "text" / f"{doc['doc_id']}.txt"
            txt_path.write_text("\n\n".join(readable), encoding="utf-8")
            print(f"{doc['doc_id']}: {len(readable)} pages")

    print(f"done: {total_pages} pages from {len(docs)} documents")


if __name__ == "__main__":
    main()