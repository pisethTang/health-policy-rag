# TODO

## 1. Ingestion

Compare 3 **chunking** strategies (ways of splitting documents into passages):

- [x] Fixed-size
- [x] Recursive
- [x] Heading-aware

<!-- ## 2. Retrieval

Azure AI Search with:

- [ ] **Hybrid search** (keyword and meaning-based search combined)
- [ ] **Reranking** (a second model re-orders results by relevance)
- [ ] Metadata filters (policy, date, category) -->

## 2. Retrieval
- [x] Provision Azure: Foundry project (embedding + chat deployments), AI Search (Free, Australia East)
- [ ] Embed chunks and build the index
- [ ] Hybrid search
- [ ] Reranking
- [ ] Metadata filters

## 3. Generation

Azure OpenAI with:

- [ ] Structured outputs
- [ ] Citations
- [ ] Refusal when the answer isn't grounded in the documents

## 4. Evaluation

- [ ] Write 50 to 100 hand-written question and answer pairs
- [ ] Measure retrieval with **recall@k** (how often the right passage is in the top k results)
- [ ] Measure answers with **LLM-as-judge** (a second LLM scores whether each answer is faithful to its sources)
- [ ] Produce a before/after table for every change

## 5. Statistics in R

- [ ] Test whether one chunking strategy is really better, using **bootstrap confidence intervals** (resampling the results to measure how uncertain a score is)
- [ ] Write it up as a Quarto report (Quarto is a publishing tool that runs R code inside a document)

## 6. Observability

MLflow tracing of each request:

- [ ] Quality
- [ ] Cost
- [ ] Latency

## 7. Guardrails

Checks on inputs and outputs:

- [ ] PII redaction (removing personal details)
- [ ] **Prompt injection** tests (inputs that try to override the system's instructions)
- [ ] Permission-aware retrieval (e.g. "staff-only" documents hidden from public users)

## 8. Agent

- [ ] Tool-calling agent, e.g. "which immunisation category applies to this role description?"
- [ ] Human approval step
- [ ] Small **MCP** server that exposes the search tool (MCP is a standard protocol for connecting AI agents to external tools and data)

## 9. Deployment

- [ ] FastAPI with authentication
- [ ] Streamlit interface
- [ ] Docker
- [ ] GitHub Actions across dev, test and prod environments
- [ ] Azure Key Vault for secrets



- [ ] Silver question set (~170 questions) to narrow confidence intervals
  - `scripts/generate_questions.py`: gpt-4.1-mini writes 1 question per page from `pages.jsonl` (pages, not chunks, so no strategy gets an advantage)
  - Prompt asks for staff-style wording (no copying policy phrasing) and questions that need a specific detail (number, condition, exception), to avoid the ceiling effect
  - Model returns the exact supporting sentence; script drops the question if that sentence is not on the cited page
  - Human spot-check of 20 random questions
  - Add `--questions` option to `search.py`; report gold and silver separately

  ## Parked (after 13 Dec deadline)
- [ ] Synonym map experiment (chatgpt / chat-gpt / chat gpt), compare with baseline-v2
- [ ] Silver question set (~170, auto-checked, 20 spot-checked), reported separately from gold
- [ ] Semantic reranking experiment
- [ ] OCR for image-only pages


- [ ] End-to-end answer eval (LLM-as-judge) to decide whether rewrite-v2 helps answer quality (decision 9)