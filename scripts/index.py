"""Create the search index, embed every chunk, and upload them to Azure AI Search.

Reads:  data/processed/chunks_fixed.jsonl, chunks_recursive.jsonl, chunks_heading.jsonl
Writes: the index named in AZURE_SEARCH_INDEX (deleted and rebuilt on every run)
"""
import json
import os
import time
from pathlib import Path

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration,
    SearchableField,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SimpleField,
    VectorSearch,
    VectorSearchProfile,
)
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
CHUNK_FILES = [
    ROOT / "data/processed/chunks_fixed.jsonl",
    ROOT / "data/processed/chunks_recursive.jsonl",
    ROOT / "data/processed/chunks_heading.jsonl",
]

# CHUNK_FILES = [
#     Path("data/processed/chunks_fixed.jsonl"),
#     Path("data/processed/chunks_recursive.jsonl"),
#     Path("data/processed/chunks_heading.jsonl"),
# ]
INDEX_NAME = os.environ["AZURE_SEARCH_INDEX"]
DIMENSIONS = 512        # embedding size; 512 keeps us well inside the Free tier's 50 MB
EMBED_BATCH = 100       # chunks sent to the embedding model per request
UPLOAD_BATCH = 200      # documents sent to the search service per request


# ---------------------------------------------------------------------------
# Step 1: define the index (its fields and how each one can be used)
# ---------------------------------------------------------------------------
def build_index() -> SearchIndex:
    fields = [
        SimpleField(name="id", type=SearchFieldDataType.String, key=True),
        SimpleField(name="chunk_id", type=SearchFieldDataType.String, filterable=True),
        SimpleField(name="strategy", type=SearchFieldDataType.String,
                    filterable=True, facetable=True),
        SimpleField(name="doc_id", type=SearchFieldDataType.String, filterable=True),
        SearchableField(name="title", type=SearchFieldDataType.String, filterable=True),
        SimpleField(name="domain", type=SearchFieldDataType.String,
                    filterable=True, facetable=True),
        SearchableField(name="section", type=SearchFieldDataType.String),
        SimpleField(name="page_start", type=SearchFieldDataType.Int32, filterable=True),
        SimpleField(name="page_end", type=SearchFieldDataType.Int32, filterable=True),
        SearchableField(name="text", type=SearchFieldDataType.String,
                        analyzer_name="en.microsoft"),
        SearchField(
            name="embedding",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
            searchable=True,
            vector_search_dimensions=DIMENSIONS,
            vector_search_profile_name="hnsw-profile",
        ),
    ]
    vector_search = VectorSearch(
        algorithms=[HnswAlgorithmConfiguration(name="hnsw")],
        profiles=[VectorSearchProfile(name="hnsw-profile", algorithm_configuration_name="hnsw")],
    )
    return SearchIndex(name=INDEX_NAME, fields=fields, vector_search=vector_search)


# ---------------------------------------------------------------------------
# Step 2: load chunks and decide what text gets embedded
# ---------------------------------------------------------------------------
def load_chunks() -> list[dict]:
    chunks = []
    for path in CHUNK_FILES:
        with path.open(encoding="utf-8") as f:
            chunks += [json.loads(line) for line in f]
    return chunks


def text_to_embed(chunk: dict) -> str:
    """Put the document title and section in front of the chunk text.

    A chunk like "No exemption allowed for this policy directive" means little
    on its own; with its title and section in front, the embedding captures
    which policy and topic it belongs to.
    """
    header = chunk["title"]
    if chunk["section"]:
        header += f"\nSection: {chunk['section']}"
    return f"{header}\n\n{chunk['text']}"


def to_search_document(chunk: dict, vector: list[float]) -> dict:
    """Shape one chunk into a document matching the index fields."""
    return {
        "id": chunk["chunk_id"].replace(":", "_"),   # keys can't contain ":"
        "chunk_id": chunk["chunk_id"],
        "strategy": chunk["strategy"],
        "doc_id": chunk["doc_id"],
        "title": chunk["title"],
        "domain": chunk["domain"],
        "section": chunk["section"],
        "page_start": chunk["page_start"],
        "page_end": chunk["page_end"],
        "text": chunk["text"],
        "embedding": vector,
    }


# ---------------------------------------------------------------------------
# Step 3: embed in batches
# ---------------------------------------------------------------------------
def embed_all(client: OpenAI, chunks: list[dict]) -> list[list[float]]:
    vectors = []
    for start in range(0, len(chunks), EMBED_BATCH):
        batch = chunks[start:start + EMBED_BATCH]
        response = client.embeddings.create(
            model=os.environ["AZURE_OPENAI_EMBEDDING_DEPLOYMENT"],
            input=[text_to_embed(c) for c in batch],
            dimensions=DIMENSIONS,
        )
        vectors += [item.embedding for item in response.data]
        print(f"  embedded {len(vectors)}/{len(chunks)}")
    return vectors


# ---------------------------------------------------------------------------
# Run everything
# ---------------------------------------------------------------------------
def main() -> None:
    started = time.time()
    credential = AzureKeyCredential(os.environ["AZURE_SEARCH_API_KEY"])
    endpoint = os.environ["AZURE_SEARCH_ENDPOINT"]
    index_client = SearchIndexClient(endpoint=endpoint, credential=credential)
    search_client = SearchClient(endpoint=endpoint, index_name=INDEX_NAME, credential=credential)
    openai_client = OpenAI(
        base_url=os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/",
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        max_retries=5,
    )

    # 1. Recreate the index from scratch, so every run gives the same result
    if INDEX_NAME in index_client.list_index_names():
        index_client.delete_index(INDEX_NAME)
        print(f"Deleted old index '{INDEX_NAME}'")
    index_client.create_index(build_index())
    print(f"Created index '{INDEX_NAME}'")

    # 2. Load and embed
    chunks = load_chunks()
    print(f"Loaded {len(chunks)} chunks. Embedding...")
    vectors = embed_all(openai_client, chunks)

    # 3. Upload
    documents = [to_search_document(c, v) for c, v in zip(chunks, vectors)]
    uploaded = 0
    for start in range(0, len(documents), UPLOAD_BATCH):
        results = search_client.upload_documents(documents[start:start + UPLOAD_BATCH])
        failed = [r.key for r in results if not r.succeeded]
        if failed:
            raise SystemExit(f"Upload failed for: {failed[:5]}")
        uploaded += len(results)
        print(f"  uploaded {uploaded}/{len(documents)}")

    # 4. Confirm what the service holds (counts can take a few seconds to update)
    time.sleep(5)
    print(f"\nIndex now holds {search_client.get_document_count()} documents")
    for name in ["fixed", "recursive", "heading"]:
        n = sum(1 for c in chunks if c["strategy"] == name)
        print(f"  {name:10s} {n}")
    print(f"Done in {time.time() - started:.0f} seconds")


if __name__ == "__main__":
    main()