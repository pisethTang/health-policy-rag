"""Download the policy PDFs listed in data/sources.csv into data/raw/.

Each URL in the CSV is a policy page. The script finds the PDF link on that
page and downloads the PDF.
"""
import csv
import html
import re
from pathlib import Path
from urllib.parse import urljoin

import requests

SOURCES = Path("data/sources.csv")
RAW_DIR = Path("data/raw")
HEADERS = {"User-Agent": "Mozilla/5.0 (health-policy-rag; personal research project)"}
PDF_LINK = re.compile(r'href="([^"]+\.pdf[^"]*)"', re.IGNORECASE)


def find_pdf_url(page_url: str) -> str | None:
    """Return the first PDF link on a policy page, or None if there isn't one."""
    resp = requests.get(page_url, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    match = PDF_LINK.search(resp.text)
    if match is None:
        return None
    href = html.unescape(match.group(1))
    return urljoin(page_url, href)


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    with SOURCES.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    for row in rows:
        out = RAW_DIR / f"{row['doc_id']}.pdf"
        if out.exists():
            print(f"skip  {out.name} (already downloaded)")
            continue

        pdf_url = find_pdf_url(row["url"])
        if pdf_url is None:
            print(f"WARN  {row['doc_id']}: no PDF link found on the page")
            continue

        resp = requests.get(pdf_url, headers=HEADERS, timeout=60)
        resp.raise_for_status()

        if not resp.content.startswith(b"%PDF"):
            print(f"WARN  {row['doc_id']}: response is not a PDF")
            continue

        out.write_bytes(resp.content)
        print(f"saved {out.name} ({len(resp.content) // 1024} KB)")


if __name__ == "__main__":
    main()