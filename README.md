# health-policy-rag

> **Unofficial project.** Not affiliated with or endorsed by SA Health or the Government of South Australia.



## What it is

A retrieval-augmented generation (RAG) assistant over 14 public SA Health policy documents. It finds the passages most likely to answer a question and cites the document and page. Architecture: [documentation/architecture/README.md](documentation/architecture/README.md).

## Retrieval results

Tested on 29 questions with checked answer locations (AI-assisted, human spot-checked). Results as of 12 Dec 2026, run `baseline-v2`.

- **recall@1**: share of questions where the top result holds the answer.
- **recall@5**: share where any of the top 5 results holds the answer.
- **MRR** (mean reciprocal rank): average of 1/rank of the first correct result. 1.0 means always first.

| Chunking | Vector recall@1 | Hybrid recall@1 | Vector MRR | Hybrid MRR |
|---|---|---|---|---|
| Fixed-size | 86% | 76% | 0.908 | 0.842 |
| Recursive | 90% | 90% | 0.928 | 0.925 |
| Heading-aware | 90% | 79% | 0.934 | 0.865 |

Vector search ranked best. Adding keyword search (hybrid) lowered rank-1 accuracy for two of three chunking strategies, because keyword matches on common words outranked the correct passages. With 29 questions, one question is worth about 3.4 points, so treat these as early findings.

Reproduce: `uv run scripts/search.py --eval --run <name>`, then `uv run scripts/report.py <name>`.

## Data source and licence

Policy documents are © Government of South Australia, sourced from sahealth.sa.gov.au and licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Documents are split into passages for search; their content is not altered.