# TODO

Status as of 12 Dec 2026.

## 1. Ingestion

Compare 3 **chunking** strategies (ways of splitting documents into passages):

- [x] Fixed-size
- [x] Recursive
- [x] Heading-aware

## 2. Retrieval

- [x] Provision Azure: Foundry project (embedding + chat deployments), AI Search (Free, Australia East)
- [x] Embed chunks and build the index (1,736 chunks, 512 dimensions)
- [x] Hybrid search (tested: lowers recall@1, so the app uses vector search)
- [x] Query rewriting (tested: lowers recall@1, off, decision 9)
- [ ] Reranking
- [ ] Metadata filters (policy, domain)

## 3. Generation

Azure OpenAI with:

- [ ] Structured outputs (JSON mode done; strict JSON schema not yet)
- [x] Citations (built from chunk metadata, not model text)
- [x] Refusal when the answer isn't grounded in the documents
- [ ] Overdue flag from a `review_date` column in `sources.csv`

## 4. Evaluation

- [ ] 50 to 100 question and answer pairs (33 so far, checked)
- [x] Measure retrieval with **recall@k** (plus recall@1 and MRR)
- [ ] Measure answers with **LLM-as-judge** (a second LLM scores whether each answer is faithful to its sources)
- [x] Before/after table for every change (`scripts/report.py`)

## 5. Statistics in R

- [ ] **Bootstrap confidence intervals** (resampling the results to measure how uncertain a score is)
- [ ] Quarto report (Quarto is a publishing tool that runs R code inside a document)

## 6. Observability

MLflow tracing of each request:

- [ ] Quality
- [ ] Cost
- [ ] Latency

## 7. Guardrails

Checks on inputs and outputs:

- [ ] PII redaction (removing personal details)
- [ ] **Prompt injection** tests (1 so far: q020)
- [ ] Permission-aware retrieval (e.g. "staff-only" documents hidden from public users)

## 8. Agent

- [ ] Tool-calling agent, e.g. "which immunisation category applies to this role description?"
- [ ] Human approval step
- [ ] Small **MCP** server that exposes the search tool (MCP is a standard protocol for connecting AI agents to external tools and data)

## 9. Deployment

- [ ] FastAPI with authentication
- [x] Streamlit interface
- [ ] Docker
- [ ] GitHub Actions across dev, test and prod environments
- [ ] Azure Key Vault for secrets
- [ ] Search query key for the app (admin key only for `index.py`)

## Parked

- [ ] Synonym map experiment (chatgpt / chat-gpt / chat gpt), compare with baseline-v2
- [ ] Silver question set (~170 questions) to narrow confidence intervals
  - `scripts/generate_questions.py`: gpt-4.1-mini writes 1 question per page from `pages.jsonl` (pages, not chunks, so no strategy gets an advantage)
  - Staff-style wording, questions that need a specific detail (avoids the ceiling effect)
  - Model returns the exact supporting sentence; script drops the question if it is not on the cited page
  - Human spot-check of 20 random questions
  - `--questions` option in `search.py`; report gold and silver separately
- [ ] OCR for image-only pages

- [ ] Stronger, separate judge model. gpt-4.1-mini currently grades its own answers (trial has no quota for gpt-4.1 or GPT-6.x; Claude needs paid API credits)