"""Search the policy index, and measure how well search finds the right page.

Two ways to run it (from the project root):

  uv run scripts/search.py "Can I use ChatGPT at work?"
      Shows the top 5 chunks for one question (hybrid search, heading-aware chunks).

  uv run scripts/search.py --eval
      Runs every evaluation question through 3 strategies x 3 search modes,
      prints a recall@5 table, and saves per-question results to
      data/eval/results/recall_per_question.csv
"""
import argparse
import csv
import json
import os
from pathlib import Path

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizedQuery
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS_FILE = ROOT / "data/eval/questions.jsonl"
# RESULTS_FILE = ROOT / "data/eval/results/recall_per_question.csv"


RESULTS_DIR = ROOT / "data/eval/results"
SUMMARY_FILE = RESULTS_DIR / "recall_summary.csv"

EMBED_DIMENSIONS = 512   # must match DIMENSIONS in index.py
TOP_K = 5                # how many chunks the assistant will send to the LLM
STRATEGIES = ["fixed", "recursive", "heading"]
MODES = ["keyword", "vector", "hybrid"]
FIELDS = ["chunk_id", "doc_id", "title", "section", "page_start", "page_end", "text"]

openai_client = OpenAI(
    base_url=os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/",
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
    max_retries=5,
)
search_client = SearchClient(
    endpoint=os.environ["AZURE_SEARCH_ENDPOINT"],
    index_name=os.environ["AZURE_SEARCH_INDEX"],
    credential=AzureKeyCredential(os.environ["AZURE_SEARCH_API_KEY"]),
)


def embed(text: str) -> list[float]:
    """Turn a question into an embedding, the same way index.py embedded the chunks."""
    response = openai_client.embeddings.create(
        model=os.environ["AZURE_OPENAI_EMBEDDING_DEPLOYMENT"],
        input=text,
        dimensions=EMBED_DIMENSIONS,
    )
    return response.data[0].embedding



REWRITE_PROMPT = """List the search terms a South Australian health policy document would use for this question.
- Reply with 3 to 8 specific terms or short phrases, separated by commas.
- Use the formal name for each thing asked about. A brand name becomes its category plus the brand,
  for example "Zoom" becomes "video conferencing software, Zoom".
- Do NOT include words that appear in every policy: SA Health, South Australia, health, policy,
  staff, department, guideline, directive.
- Do not answer the question."""

def rewrite_query(question: str) -> str:
    """Return the question followed by a policy-language version of it, for searching.

    Keeping the user's own words and adding the rewrite means search still sees the
    original question if the rewrite drifts.
    """
    response = openai_client.chat.completions.create(
        model=os.environ["AZURE_OPENAI_CHAT_DEPLOYMENT"],
        temperature=0,
        messages=[{"role": "system", "content": REWRITE_PROMPT},
                  {"role": "user", "content": question}],
    )
    rewrite = response.choices[0].message.content
    if not rewrite:
        return question 
    
    return f"{question}\n{rewrite.strip()}"

def search(question: str, strategy: str, mode: str = "hybrid",
           vector: list[float] | None = None) -> list[dict]:
    """Return the top 5 chunks for a question, from one strategy's chunks only.

    mode = "keyword": match words only
           "vector":  match meaning only (embeddings)
           "hybrid":  both, with the two result lists merged by Azure
    """
    search_text = question if mode in ("keyword", "hybrid") else None
    vector_queries = None
    if mode in ("vector", "hybrid"):
        if vector is None:
            vector = embed(question)
        vector_queries = [VectorizedQuery(vector=vector, k_nearest_neighbors=50,
                                          fields="embedding")]
    results = search_client.search(
        search_text=search_text,
        vector_queries=vector_queries,
        filter=f"strategy eq '{strategy}'",
        select=FIELDS,
        top=TOP_K,
    )
    return [dict(r) for r in results]


# def is_hit(chunk: dict, question: dict) -> bool:
#     """True if the chunk is from the right document and covers one of the right pages."""
#     if chunk["doc_id"] != question["doc_id"]:
#         return False
#     return any(chunk["page_start"] <= p <= chunk["page_end"] for p in question["pages"])



def is_hit(chunk: dict, question: dict) -> bool:
    """True if the chunk covers any accepted answer location.

    The main location is doc_id + pages. Optional "also_in" lists other
    documents and pages that state the same answer.
    """
    locations = [{"doc_id": question["doc_id"], "pages": question["pages"]}]
    locations += question.get("also_in", [])
    for loc in locations:
        if chunk["doc_id"] == loc["doc_id"] and any(
            chunk["page_start"] <= p <= chunk["page_end"] for p in loc["pages"]
        ):
            return True
    return False


def first_hit_rank(chunks: list[dict], question: dict) -> int | None:
    """Position (1-5) of the first correct chunk, or None if none of the 5 are correct."""
    for rank, chunk in enumerate(chunks, start=1):
        if is_hit(chunk, question):
            return rank
    return None


# ---------------------------------------------------------------------------
# Mode 1: one question, show the results
# ---------------------------------------------------------------------------
def show(question: str) -> None:
    chunks = search(question, strategy="heading", mode="hybrid")
    print(f"\nQuestion: {question}\nTop {TOP_K} chunks (hybrid search, heading-aware):\n")
    for rank, c in enumerate(chunks, start=1):
        pages = (f"p{c['page_start']}" if c["page_start"] == c["page_end"]
                 else f"p{c['page_start']}-{c['page_end']}")
        print(f"{rank}. {c['title']}  |  {c['section']}  |  {pages}")
        print("   " + c["text"][:200].replace("\n", " ") + "...\n")


# ---------------------------------------------------------------------------
# Mode 2: evaluate recall@5 on every question with a known answer location
# ---------------------------------------------------------------------------
def evaluate(run_name: str, rewrite: bool = False) -> None:
    with QUESTIONS_FILE.open(encoding="utf-8") as f:
        all_questions = [json.loads(line) for line in f]
    questions = [q for q in all_questions if q["doc_id"]]
    unverified = sum(1 for q in questions if not q.get("verified"))
    print(f"{len(questions)} questions with a known answer location "
          f"({len(all_questions) - len(questions)} out-of-scope/adversarial skipped)")
    if unverified:
        print(f"WARNING: {unverified} of them are not verified yet; treat these numbers as provisional")

    rows = []
    for q in questions:
        query = rewrite_query(q["question"]) if rewrite else q["question"]
        vector = embed(query)            # embed once, reuse for all 6 vector searches
        for strategy in STRATEGIES:
            for mode in MODES:
                chunks = search(query, strategy, mode, vector=vector)
                rank = first_hit_rank(chunks, q)
                rows.append({"question_id": q["id"], "type": q["type"], "strategy": strategy,
                             "mode": mode, "hit": int(rank is not None), "rank": rank or ""})
        print(f"  searched {q['id']}")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    per_question_file = RESULTS_DIR / f"recall_{run_name}.csv"
    with per_question_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nrecall@{TOP_K} for run '{run_name}' "
          f"(share of questions where a correct chunk is in the top {TOP_K})\n")
    print(f"{'strategy':<12}" + "".join(f"{m:>10}" for m in MODES))
    summary = []
    for strategy in STRATEGIES:
        line = f"{strategy:<12}"
        for mode in MODES:
            hits = [r["hit"] for r in rows if r["strategy"] == strategy and r["mode"] == mode]
            recall = sum(hits) / len(hits)
            line += f"{recall:>10.0%}"
            summary.append({"run": run_name, "strategy": strategy, "mode": mode,
                            "recall_at_5": round(recall, 3), "n_questions": len(hits)})
        print(line)

    write_header = not SUMMARY_FILE.exists()
    with SUMMARY_FILE.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]))
        if write_header:
            writer.writeheader()
        writer.writerows(summary)

    misses = sorted({r["question_id"] for r in rows
                     if r["strategy"] == "heading" and r["mode"] == "hybrid" and not r["hit"]})
    print(f"\nMissed by heading + hybrid: {', '.join(misses) or 'none'}")
    print(f"Per-question results: {per_question_file.relative_to(ROOT)}")
    print(f"Totals added to:      {SUMMARY_FILE.relative_to(ROOT)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("question", nargs="?", help="a question to search for")
    parser.add_argument("--eval", action="store_true", help="measure recall@5")
    parser.add_argument("--run", default="baseline", help="name for this evaluation run (used in result file names)")
    parser.add_argument("--rewrite", action="store_true", help="rewrite each question into policy language before searching")
    args = parser.parse_args()
    if args.eval:
        evaluate(args.run, args.rewrite)
    elif args.question:
        show(args.question)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()