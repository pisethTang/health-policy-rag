"""Print a quick summary of each downloaded PDF."""
from pathlib import Path

from pypdf import PdfReader

for pdf in sorted(Path("data/raw").glob("*.pdf")):
    reader = PdfReader(pdf)
    text = reader.pages[0].extract_text() or ""
    print(f"=== {pdf.name}: {len(reader.pages)} pages")
    print(text[:500])
    print()