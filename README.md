# health-policy-rag

> **Unofficial project.** Not affiliated with or endorsed by SA Health or the Government of South Australia.


![Answer with its source passage open](documentation/imgs/screenshot.png)

## How to run

Needs an Azure OpenAI resource with `text-embedding-3-small` and `gpt-4.1-mini` deployed, and an Azure AI Search service.

```bash
cp .env.example .env              # then fill in your endpoints and keys
uv sync                           # install dependencies from uv.lock
uv run scripts/download.py        # 14 PDFs from sahealth.sa.gov.au
uv run scripts/extract.py         # PDF text → data/processed/pages.jsonl
uv run scripts/chunk.py           # 3 chunking strategies
uv run scripts/index.py           # embed and upload to Azure AI Search
uv run streamlit run app.py       # open http://localhost:8501
```

Command line: `uv run scripts/answer.py "your question" --debug`

## Known limitations

- **Vocabulary gap.** Questions that don't use the policies' wording can miss. "Can staff use ChatGPT to summarise public documents?" retrieves no AI Policy chunk, because the policy writes "Chat-GPT" once, inside an appendix list. Query rewriting fixed this case but lowered rank-1 accuracy from 90% to 59% overall, so it is off ([decision 9](documentation/decision.md)).
- **Images are not read.** Text inside images and diagrams (for example the high-risk medicines list) is not extracted.
- **Overdue policies are not flagged yet.** Several source policies are past their review date.
- **Small test set.** 29 questions, many in the policies' own wording, which likely overstates retrieval quality.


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


### Answer quality (LLM-as-judge)

gpt-4.1-mini graded the assistant's answers against gold answers (it grades its own output, so scores are likely optimistic). On 29 in-scope questions: 27 answered, 21 fully correct, 6 partially correct; 2 wrongly refused. 3 of 4 out-of-scope or adversarial questions were refused. Half the partial answers miss only an "overdue for review" warning, which is not built yet.

## Data source and licence

Policy documents are © Government of South Australia, sourced from sahealth.sa.gov.au and licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Documents are split into passages for search; their content is not altered.