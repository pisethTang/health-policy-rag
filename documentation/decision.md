# Decisions

## 1. Store policy page URLs, not direct PDF URLs
- **Decision:** `sources.csv` holds each policy's web page; `download.py` finds the PDF link on it.
- **Why:** Direct PDF URLs only work with a changing `?MOD=...&CACHEID=...` code. Without it, some return 404.
- **Considered:** Copying full PDF URLs by hand (fragile, breaks when SA Health updates a file).

## 2. Don't commit PDFs to the repo
- **Decision:** PDFs are downloaded by script and listed in `.gitignore`.
- **Why:** Keeps the repo small; anyone can re-download with one command.

## 3. Remove headers, footers and contents lines during extraction
- **Decision:** `extract.py` drops "OFFICIAL" labels, "Page X of Y" lines, 2012 footers and contents lines.
- **Why:** Headers repeat on every page and pollute chunks. Contents lines duplicate headings, which breaks heading detection and wastes search results.

## 4. Cite the PDF page number, not the printed page number
- **Decision:** Citations use the page number from the PDF file.
- **Why:** In 2012 documents the printed number differs (PDF page 3 says "Page 2 of 16"). The PDF page is where a reader lands when they open the file.

## 5. Compare 3 chunking strategies, plus a full-document baseline
- **Decision:** Fixed-size, recursive and heading-aware chunks, plus sending whole documents with no retrieval.
- **Why:** To measure which works best on this data, not assume it.

## 6. Use Global Standard deployments
- **Decision:** Models are deployed as Global Standard (pay per use).
- **Why:** Highest rate limits and available on the free trial.
- **Trade-off:** Requests may be processed outside Australia. Acceptable here because all documents are public. A real deployment with patient data would need an Australia-only (data zone or regional) deployment.



## 7. Embed at 512 dimensions instead of 1536
- **Decision:** `text-embedding-3-small` is called with `dimensions=512`.
- **Measured:** 512 dims uses 5.89 MB of the Free tier's 25 MB vector quota (23.6%).
  Scaling by 3 gives an estimated ~17.7 MB (71%) for 1536 dims.
- **Why 512:** Leaves room for re-indexing experiments and more documents.
- **Trade-off:** A small loss in retrieval accuracy. Could be tested later by re-indexing at 1536 and comparing recall@5.


## 8. Report recall@1 and MRR alongside recall@5
- **Decision:** `scripts/report.py` computes recall@1, recall@5 and MRR from saved runs and compares runs side by side.
- **Why:** baseline-v2 reached 97–100% recall@5, so it could no longer separate the chunking strategies. recall@1 and MRR also reward ranking the correct chunk higher, which matters because the model reads chunks in order.
- **Design:** search.py runs experiments (calls Azure); report.py only reads saved CSVs, so analysis costs nothing and can be repeated.


## 9. Keep query rewriting off
- **Decision:** `--rewrite` stays off by default in search.py and answer.py.
- **Why:** rewrite-v2 fixed vocabulary-gap questions (e.g. "ChatGPT" vs the policy's "Chat-GPT") but lowered rank-1 accuracy (recall@1) from 90% to 59% overall.

**End-to-end check (13 Dec 2026, gpt-4.1-mini as judge, 29 in-scope + 4 out-of-scope questions):**

| | No rewrite | Rewrite-v2 |
|---|---|---|
| Answered (in scope) | 27/29 | 29/29 |
| Fully correct | 21/29 | 20/29 |
| Wrong | 0 | 1 |
| Out of scope refused | 3/4 | 4/4 |

Rewriting removed 2 false refusals but added 1 wrong answer and 2 weaker answers. Net about one question, within noise for this sample and judge. Decision unchanged: off. A wrong answer is worse than a refusal for policy questions.

Side finding: with rewriting on, Azure's content filter blocked the prompt-injection test (q020), because the rewrite call sends the question alone. `answer()` now turns content-filter blocks into refusals instead of crashing.